import re
import cv2
from pathlib import Path
from uuid import uuid4
from fastapi.responses import FileResponse
import shutil
import subprocess
import logging
from src.safeye.api.person_search import router as person_search_router
from src.safeye.api.surveillance import router as surveillance_router
from src.safeye.database.surveillance_store import SurveillanceStore
from fastapi import FastAPI, File, HTTPException, UploadFile
from src.safeye.api.fighting import router as fighting_router
from src.safeye.api.sql_dashboard import router as sql_dashboard_router
from src.safeye.database.tracking_store import TrackingStore
from src.safeye.tracking.person_tracker import PersonTracker
from src.safeye.api.auth import router as auth_router
from src.safeye.api.person_directory import router as directory_router
from src.safeye.database.sync_tracking_sql import sync_video_to_sql


from .dip import router as dip_router


logger = logging.getLogger(__name__)

app = FastAPI(
    title="SafEye API",
    description="Backend for SafEye person tracking and video processing",
    version="0.1.0",
)

app.include_router(person_search_router)
app.include_router(surveillance_router)
app.include_router(fighting_router)
app.include_router(sql_dashboard_router)
app.include_router(auth_router)
app.include_router(directory_router)

app.include_router(dip_router)

@app.get("/")
def home():
    return {
        "application": "SafEye",
        "message": "SafEye backend is running",
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "safeye-backend",
    }

PROJECT_ROOT = Path(__file__).resolve().parents[3]
UPLOAD_DIR = PROJECT_ROOT / "datasets" / "uploads"

ALLOWED_EXTENSIONS = {".mp4", ".avi"}
MAX_FILE_SIZE = 100 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024


@app.post("/videos/upload")
async def upload_video(file: UploadFile = File(...)):
    original_name = Path(file.filename or "").name
    extension = Path(original_name).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only MP4 and AVI videos are supported.",
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    video_id = uuid4().hex
    saved_name = f"{video_id}{extension}"
    saved_path = UPLOAD_DIR / saved_name

    total_size = 0

    try:
        with saved_path.open("wb") as output:
            while chunk := await file.read(CHUNK_SIZE):
                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Video exceeds the 100 MB limit.",
                    )

                output.write(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty.",
            )

    except Exception:
        saved_path.unlink(missing_ok=True)
        raise

    finally:
        await file.close()

    surveillance_db = SurveillanceStore()

    try:
        surveillance_db.create_session(
        video_id=video_id,
        camera_id="uploaded_video_01",
        filename=original_name,
        location="Uploaded Surveillance Video",
    )
    finally:
        surveillance_db.close()

    return {
        "video_id": video_id,
        "filename": original_name,
        "status": "uploaded",
        "size_bytes": total_size,
    }

PROCESSED_DIR = PROJECT_ROOT / "runs" / "processed"
MAX_PROCESS_FRAMES = 60


@app.post("/videos/{video_id}/process")
def process_video(video_id: str):

    if not re.fullmatch(r"[0-9a-f]{32}", video_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid video ID.",
        )

    video_path = next(
        (
            path
            for extension in ALLOWED_EXTENSIONS
            if (path := UPLOAD_DIR / f"{video_id}{extension}").is_file()
        ),
        None,
    )

    if video_path is None:
        raise HTTPException(
            status_code=404,
            detail="Uploaded video not found.",
        )

    model_path = PROJECT_ROOT / "yolo26n.pt"

    if not model_path.is_file():
        raise HTTPException(
            status_code=500,
            detail="YOLO model weights are missing.",
        )

    capture = cv2.VideoCapture(str(video_path))

    if not capture.isOpened():
        raise HTTPException(
            status_code=400,
            detail="Unable to open the video.",
        )

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    output_name = f"{video_id}_tracked.mp4"
    output_path = PROCESSED_DIR / output_name

    writer = None
    completed = False
    frame_count = 0
    last_tracks = []

    # Open the NoSQL tracking database
    tracking_store = TrackingStore()

    try:
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = capture.get(cv2.CAP_PROP_FPS)

        if width <= 0 or height <= 0:
            raise HTTPException(
                status_code=400,
                detail="Invalid video dimensions.",
            )

        if fps <= 0 or fps > 120:
            fps = 25.0

        writer = cv2.VideoWriter(
            str(output_path),
            cv2.VideoWriter_fourcc(*"mp4v"),
            fps,
            (width, height),
        )

        if not writer.isOpened():
            raise HTTPException(
                status_code=500,
                detail="Unable to create processed video.",
            )

        tracker = PersonTracker(
            model_path=model_path,
            camera_id="uploaded_video_01",
            confidence=0.25,
        )

    
        while frame_count < MAX_PROCESS_FRAMES:
            success, frame = capture.read()

            if not success:
                break

            result = tracker.process_frame(frame)
            last_tracks = result["tracks"]

            # Register tracked people in the surveillance database
            surveillance_db = SurveillanceStore()

            try:
                for person in last_tracks:
                    surveillance_db.link_track(
                        video_id=video_id,
                        camera_id="uploaded_video_01",
                        track_id=person["track_id"],
                    )
            finally:
                surveillance_db.close()

            for person in last_tracks:
                x1, y1, x2, y2 = map(int, person["bbox"])
                track_id = person["track_id"]

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2,
                )

                cv2.putText(
                    frame,
                    f"ID {track_id}",
                    (x1, max(y1 - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2,
                )

                       # Save the annotated video frame
            writer.write(frame)

            # Store tracking information in TinyDB
            tracking_store.save_frame(
                video_id=video_id,
                camera_id="uploaded_video_01",
                frame_number=frame_count + 1,
                timestamp_seconds=frame_count / fps,
                detections=last_tracks,
            )

            frame_count += 1

        if frame_count == 0:
            raise HTTPException(
                status_code=400,
                detail="No readable frames found.",
            )
        surveillance_db = SurveillanceStore()

        try:
            surveillance_db.update_session(
            video_id=video_id,
            status="processed",
            frames_processed=frame_count,
            duration_seconds=frame_count / fps,
        )
        finally:
            surveillance_db.close()

        completed = True

    finally:
        capture.release()

        if writer is not None:
            writer.release()

        # Close the NoSQL database
        tracking_store.close()

        if not completed:
            output_path.unlink(missing_ok=True)

    # Step 1: Find FFmpeg on the computer
    ffmpeg_path = shutil.which("ffmpeg")

    if ffmpeg_path is None:
        raise HTTPException(
            status_code=500,
            detail="FFmpeg is not installed or not available in PATH.",
        )

    # Step 2: Define the browser-compatible video filename
    browser_output_name = f"{video_id}_browser.mp4"
    browser_output_path = PROCESSED_DIR / browser_output_name

    # Step 3: Configure FFmpeg to convert the video to H.264
    command = [
        ffmpeg_path,
        "-y",
        "-i", str(output_path),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-an",
        str(browser_output_path),
    ]

    # Step 4: Run FFmpeg conversion
    try:
        subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
            timeout=120,
        )

    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=500,
            detail="Video conversion timed out.",
        )

    except subprocess.CalledProcessError:
        raise HTTPException(
            status_code=500,
            detail="FFmpeg failed to convert the video.",
        )

    # Step 5: Verify that the converted video exists
    if (
        not browser_output_path.is_file()
        or browser_output_path.stat().st_size == 0
    ):
        raise HTTPException(
            status_code=500,
            detail="Browser-compatible video was not created.",
        )

    
    # Automatically index people after video tracking.
    # OSNet runs using the separate Python 3.11 environment.

    reid_python = (
        PROJECT_ROOT / ".venv-reid" / "Scripts" / "python.exe"
    )

    indexing_status = "not_started"
    indexed_tracks = None

    if not reid_python.is_file():
        indexing_status = "environment_missing"

    else:
        command = [
            str(reid_python),
            "-m",
            "src.safeye.reid.index_video",
            "--video-id",
            video_id,
        ]

        try:
            indexing_result = subprocess.run(
                command,
                cwd=str(PROJECT_ROOT),
                capture_output=True,
                text=True,
                timeout=300,
                check=False,
            )

            if indexing_result.returncode == 0:
                indexing_status = "completed"
                logger.info(
                    "OSNet indexing completed for %s: %s",
                    video_id,
                    indexing_result.stdout,
                )
            else:
                indexing_status = "failed"
                logger.error(
                    "OSNet indexing failed for %s: %s",
                    video_id,
                    indexing_result.stderr,
                )

        except subprocess.TimeoutExpired:
            indexing_status = "timeout"
            logger.error(
                "OSNet indexing timed out for %s",
                video_id,
            )
        except OSError as exc:
            indexing_status = "failed"
            logger.error(
                "Could not launch OSNet indexing: %s",
                exc,
            )

    # Synchronize TinyDB tracking records to SQLite
    sql_sync = sync_video_to_sql(video_id)
    # Step 6: Return the processing result
    return {
        "video_id": video_id,
        "status": "processed",
        "sql_sync": sql_sync,
        "frames_processed": frame_count,
        "last_frame_person_count": len(last_tracks),
        "last_frame_tracks": last_tracks,
        "output_file": browser_output_name,
        "result_url": f"/videos/{video_id}/result",
        "person_indexing_status": indexing_status,
    }

@app.get("/videos/{video_id}/result")
def get_processed_video(video_id: str):
    
    if not re.fullmatch(r"[0-9a-f]{32}", video_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid video ID.",
        )

    video_path = (
        PROCESSED_DIR / f"{video_id}_browser.mp4"
    )

    if not video_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Processed video not found.",
        )

    return FileResponse(
        path=video_path,
        media_type="video/mp4",
        filename=video_path.name,
        content_disposition_type="inline",
    )

@app.get("/videos/{video_id}/tracks")
def get_video_tracks(video_id: str):

    # Validate the video ID
    if not re.fullmatch(r"[0-9a-f]{32}", video_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid video ID.",
        )

    # Open the database
    tracking_store = TrackingStore()

    try:
        records = tracking_store.get_video_tracks(video_id)
        unique_ids = tracking_store.get_unique_track_ids(video_id)

    finally:
        tracking_store.close()

    # Return the saved tracking information
    return {
        "video_id": video_id,
        "total_records": len(records),
        "unique_track_count": len(unique_ids),
        "unique_track_ids": unique_ids,
        "tracks": records,
    }
