
import { useEffect, useState } from "react";
import {
  Search,
  UserRound,
  History,
  ChevronDown,
  ChevronUp,
} from "lucide-react";

import PersonSearchPanel from "./PersonSearchPanel.jsx";


export default function PersonDirectory() {
  const [persons, setPersons] = useState([]);
  const [total, setTotal] = useState(0);
  const [query, setQuery] = useState("");
  const [selectedId, setSelectedId] = useState(null);
  const [history, setHistory] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    const token = sessionStorage.getItem("safeye_access_token");

    fetch("/api/directory/persons?limit=500", {
      signal: controller.signal,
      headers: token
        ? { Authorization: `Bearer ${token}` }
        : {},
    })
      .then((response) => {
        if (!response.ok) throw new Error("Could not load persons");
        return response.json();
      })
      .then((data) => {
        setPersons(data.persons || []);
        setTotal(data.total || 0);
      })
      .catch((err) => {
        if (err.name !== "AbortError") setError(err.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, []);

  async function viewHistory(person) {
    if (selectedId === person.id) {
      setSelectedId(null);
      setHistory(null);
      return;
    }

    setSelectedId(person.id);
    setHistory(null);

    try {
      const response = await fetch(
        `/api/directory/persons/${encodeURIComponent(person.id)}/history`
      );

      if (!response.ok) throw new Error("History unavailable");

      setHistory(await response.json());
    } catch (err) {
      setError(err.message);
    }
  }

  const filtered = persons.filter((person) =>
    person.display_id.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <div className="sf-content">
        <section className="sf-person-search-section">
  <div className="sf-section-heading">
    <div>
      <span className="sf-kicker">AI-POWERED RE-IDENTIFICATION</span>
      <h2>Search for a Person</h2>
      <p>
        Upload a reference photograph to find visually similar
        people in previously analyzed surveillance recordings.
      </p>
    </div>
  </div>

  <PersonSearchPanel />
</section>
      <div className="sf-welcome">
        <div>
          <span className="sf-kicker">PERSON REGISTRY</span>
          <h2>Person Directory</h2>
          <p>
            Browse provisional person identities and linked
            tracking histories from the SQL database.
          </p>
        </div>
        <div className="sf-directory-count">
          {total} registered records
        </div>
      </div>

      <section className="sf-panel">
        <div className="sf-directory-toolbar">
          <div className="sf-directory-search">
            <Search size={18} />
            <input
              placeholder="Search person ID..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
        </div>

        {error && <div className="sf-error">{error}</div>}

        {loading ? (
          <p className="sf-directory-message">Loading person records...</p>
        ) : filtered.length === 0 ? (
          <p className="sf-directory-message">No matching records.</p>
        ) : (
          <div className="sf-person-grid">
            {filtered.map((person) => (
              <div className="sf-person-card" key={person.id}>
                <div className="sf-person-avatar">
                  <UserRound size={30} />
                </div>

                <strong>{person.display_id}</strong>

                <span className="sf-person-status">
                  {person.identity_status}
                </span>

                <p>
                  {person.track_count} linked track
                  {person.track_count !== 1 ? "s" : ""}
                </p>

                <button onClick={() => viewHistory(person)}>
                  <History size={16} />
                  View History
                  {selectedId === person.id
                    ? <ChevronUp size={15} />
                    : <ChevronDown size={15} />}
                </button>

                {selectedId === person.id && history && (
                  <div className="sf-person-history">
                    {history.tracks.length === 0 && (
                      <p>No tracking history available.</p>
                    )}

                    {history.tracks.map((track) => (
                      <div
                        key={`${track.session_id}-${track.local_track_id}`}
                      >
                        <div>Session: {track.session_id.slice(0, 10)}...</div>
                        <div>Local Track: {track.local_track_id}</div>
                        <div>
                          First seen: {track.first_seen_seconds ?? "Unknown"}s
                        </div>
                        <div>
                          Last seen: {track.last_seen_seconds ?? "Unknown"}s
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
