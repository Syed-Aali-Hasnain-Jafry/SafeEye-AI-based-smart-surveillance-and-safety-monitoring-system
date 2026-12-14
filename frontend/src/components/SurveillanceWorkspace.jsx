
import { useState } from "react";
import AITrackingPanel from "./AITrackingPanel.jsx";


export default function SurveillanceWorkspace() {
  const [video, setVideo] = useState(null);
  const [videoURL, setVideoURL] = useState("");

  function handleVideoChange(event) {
    const file = event.target.files?.[0];

    if (!file) return;

    if (videoURL) {
      URL.revokeObjectURL(videoURL);
    }

    setVideo(file);
    setVideoURL(URL.createObjectURL(file));
  }

  return (
    <div style={{ padding: "30px", color: "#eaf2ff" }}>
      <h2>AI Surveillance</h2>
      <p style={{ color: "#9eb3d1" }}>
        Upload surveillance footage and analyze people using
        YOLO and ByteTrack.
      </p>

      <div className="sf-panel" style={{ padding: 24 }}>
        <h3>Video Source</h3>

        <input
          type="file"
          accept="video/mp4,video/avi"
          onChange={handleVideoChange}
        />

        {videoURL && (
          <video
            src={videoURL}
            controls
            style={{
              width: "100%",
              marginTop: 20,
              borderRadius: 12,
              maxHeight: 450,
              background: "black",
            }}
          />
        )}

        {video && (
          <p style={{ color: "#8eb9e8" }}>
            Selected: {video.name}
          </p>
        )}
      </div>

      <div className="sf-panel" style={{
        padding: 24,
        marginTop: 20,
      }}>
        <h3>AI Person Tracking</h3>
        <AITrackingPanel />
      </div>

      
    </div>
  );
}
