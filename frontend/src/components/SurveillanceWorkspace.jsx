
import { useEffect, useState } from "react";
import { UploadCloud, Video, Users, ShieldCheck } from "lucide-react";

import AITrackingPanel from "./AITrackingPanel.jsx";
import DipPanel from "./DipPanel.jsx";

export default function SurveillanceWorkspace() {
  const [videoFile, setVideoFile] = useState(null);
  const [videoUrl, setVideoUrl] = useState("");
  const [trackedIds, setTrackedIds] = useState(0);

  useEffect(() => {
    if (!videoFile) {
      setVideoUrl("");
      return;
    }

    const objectUrl = URL.createObjectURL(videoFile);
    setVideoUrl(objectUrl);

    return () => URL.revokeObjectURL(objectUrl);
  }, [videoFile]);

  function handleVideoChange(event) {
    const file = event.target.files?.[0];

    if (!file) return;

    setVideoFile(file);
    setTrackedIds(0);
  }

  function clearVideo() {
    setVideoFile(null);
    setTrackedIds(0);
  }

  return (
    <div className="sf-content">
      <div className="sf-welcome">
        <div>
          <span className="sf-kicker">
            INTELLIGENT VIDEO ANALYSIS
          </span>

          <h2>AI Surveillance Workspace</h2>

          <p>
            Upload surveillance footage and analyze detected
            people using YOLO and ByteTrack.
          </p>
        </div>

        <div className="sf-directory-count">
          {trackedIds} Track IDs (Last Analysis)
        </div>
      </div>

      <section className="sf-panel" style={{ padding: 26 }}>
        <div style={{
          display: "flex",
          alignItems: "center",
          gap: 12,
          marginBottom: 22,
        }}>
          <Video size={22} color="#65b7ff" />

          <div>
            <h3 style={{ margin: 0 }}>Video Source</h3>
            <p style={{
              color: "#91a9c6",
              fontSize: 12,
              marginBottom: 0,
            }}>
              Select a local surveillance recording.
            </p>
          </div>
        </div>

        {!videoFile ? (
          <label className="sf-video-upload">
            <UploadCloud size={36} />

            <strong>Select Surveillance Video</strong>

            <span>MP4 or AVI • Maximum upload: 100 MB</span>

            <input
              type="file"
              accept=".mp4,.avi,video/mp4,video/x-msvideo"
              onChange={handleVideoChange}
              hidden
            />
          </label>
        ) : (
          <div>
            <video
              src={videoUrl}
              key={videoUrl}
              controls
              style={{
                width: "100%",
                maxHeight: 430,
                borderRadius: 12,
                background: "#050a12",
              }}
            />

            <div style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: 12,
              flexWrap: "wrap",
              marginTop: 15,
            }}>
              <span style={{ color: "#b8cbe6", fontSize: 13 }}>
                {videoFile.name}
              </span>

              <button
                type="button"
                className="sf-primary-button"
                onClick={clearVideo}
              >
                Remove Video
              </button>
            </div>
          </div>
        )}
      </section>

      <section
        className="sf-panel sf-tracking-workspace"
        style={{ padding: 26, marginTop: 24 }}
      >
        <div style={{
          display: "flex",
          alignItems: "center",
          gap: 12,
          marginBottom: 18,
        }}>
          <Users size={22} color="#65b7ff" />
          <h3 style={{ margin: 0 }}>AI Person Tracking</h3>
        </div>

        <AITrackingPanel
          videoFile={videoFile}
          onTrackingComplete={setTrackedIds}
        />
      </section>      <DipPanel apiBase="/api" />

      <p style={{
        color: "#7f9ab9",
        fontSize: 12,
        marginTop: 20,
        display: "flex",
        alignItems: "center",
        gap: 8,
      }}>
        <ShieldCheck size={15} />
        Local track IDs identify trajectories, not verified identities.
      </p>
    </div>
  );
}
