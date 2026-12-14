
import { useState } from "react";
import "./PersonSearchPanel.css";

export default function PersonSearchPanel() {
  const [photo, setPhoto] = useState(null);
  const [preview, setPreview] = useState("");
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function handlePhotoChange(event) {
    const file = event.target.files?.[0];

    if (preview) URL.revokeObjectURL(preview);

    setPhoto(file || null);
    setPreview(file ? URL.createObjectURL(file) : "");
    setMatches([]);
    setError("");
  }

  async function handleSearch() {
    if (!photo) {
      setError("Please select a reference photograph.");
      return;
    }

    setLoading(true);
    setError("");
    setMatches([]);

    try {
      const formData = new FormData();
      formData.append("file", photo);

      const response = await fetch(
        "/api/persons/search/photo",
        {
          method: "POST",
          body: formData,
        }
      );

      if (!response.ok) {
        let message = "Person search failed.";

        try {
          const body = await response.json();
          message = body.detail || message;
        } catch {
          // Keep default message.
        }

        throw new Error(message);
      }

      const data = await response.json();
      setMatches(data.matches || []);
    } catch (err) {
      setError(err.message || "Search failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="person-search-panel">
      <div className="person-search-header">
        <h2>Person Search</h2>
        <p>
          Upload a reference image to find visually
          similar people in processed surveillance footage.
        </p>
      </div>

      <div className="person-search-controls">
        <input
          type="file"
          accept="image/jpeg,image/png"
          onChange={handlePhotoChange}
        />

        <button
          type="button"
          onClick={handleSearch}
          disabled={loading || !photo}
        >
          {loading ? "Searching..." : "Search Person"}
        </button>
      </div>

      {preview && (
        <div className="person-search-preview">
          <h3>Reference Photograph</h3>
          <img src={preview} alt="Reference person" />
        </div>
      )}

      {error && (
        <p className="person-search-error">{error}</p>
      )}

      {matches.length > 0 && (
        <div className="person-search-results">
          <h3>Appearance-Based Matches</h3>

          <div className="person-match-grid">
            {matches.map((match, index) => (
              <div
                className="person-match-card"
                key={`${match.video_id}-${match.track_id}-${index}`}
              >
                <div className="person-match-rank">
                  Match #{index + 1}
                </div>

                <div className="person-match-details">
                  <p>
                    <strong>Track ID:</strong>{" "}
                    {match.track_id}
                  </p>

                  <p>
                    <strong>Similarity:</strong>{" "}
                    {match.similarity.toFixed(4)}
                  </p>

                  <p>
                    <strong>Video:</strong>{" "}
                    {match.video_id}
                  </p>

                  <p>
                    <strong>Frame:</strong>{" "}
                    {match.frame_number}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {matches.length === 0 && !loading && !error && photo && (
        <p className="person-search-hint">
          Click Search Person to find potential matches.
        </p>
      )}
    </section>
  );
}
