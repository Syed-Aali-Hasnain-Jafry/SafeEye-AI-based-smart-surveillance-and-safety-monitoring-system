import { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Camera,
  ChevronRight,
  Database,
  LayoutDashboard,
  Search,
  Shield,
  Users,
  Video,
} from "lucide-react";
import "./Dashboard.css";
import SurveillanceWorkspace from "./SurveillanceWorkspace.jsx";
import PersonDirectory from "./PersonDirectory.jsx";



const navigation = [
  { id: "overview", label: "Overview", Icon: LayoutDashboard },
  { id: "workspace", label: "AI Surveillance", Icon: Video },
  { id: "people", label: "Person Directory", Icon: Users },
  { id: "incidents", label: "Incident Center", Icon: AlertTriangle },
];

export default function Dashboard({ children }) {
  const [page, setPage] = useState("overview");
  const [summary, setSummary] = useState(null);
  const [sessions, setSessions] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (page !== "overview") return;

    const controller = new AbortController();
    const token = sessionStorage.getItem("safeye_access_token");

    async function load() {
      setLoading(true);
      setError("");

      try {
        const headers = token
          ? { Authorization: `Bearer ${token}` }
          : {};

        const [statsResponse, sessionsResponse] = await Promise.all([
          fetch("/api/dashboard/summary", {
            headers,
            signal: controller.signal,
          }),
          fetch("/api/dashboard/sessions", {
            headers,
            signal: controller.signal,
          }),
        ]);

        if (!statsResponse.ok || !sessionsResponse.ok) {
          throw new Error("Dashboard API is unavailable.");
        }

        const stats = await statsResponse.json();
        const history = await sessionsResponse.json();

        setSummary(stats);
        setSessions(history.sessions || []);
      } catch (err) {
        if (err.name !== "AbortError") {
          setError(err.message);
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }

    load();
    return () => controller.abort();
  }, [page]);

  const metrics = [
    {
      label: "Registered Cameras",
      value: summary?.cameras,
      Icon: Camera,
    },
    {
      label: "Video Sessions",
      value: summary?.video_sessions,
      Icon: Video,
    },
    {
      label: "Provisional Person Records",
      value: summary?.registered_persons,
      Icon: Users,
    },
    {
      label: "Track Observations",
      value: summary?.tracking_observations,
      Icon: Activity,
    },
    {
      label: "Recorded Incidents",
      value: summary?.incidents,
      Icon: AlertTriangle,
    },
    {
      label: "Unread Alerts",
      value: summary?.unread_alerts,
      Icon: Shield,
    },
  ];

  return (
    <div className="sf-dashboard">
      <aside className="sf-sidebar">
        <div className="sf-sidebar-brand">
          <span className="sf-brand-mark"><Shield size={23} /></span>
          <span>SAFEYE</span>
        </div>

        <div className="sf-sidebar-section">WORKSPACE</div>

        <nav className="sf-navigation" aria-label="Main navigation">
          {navigation.map(({ id, label, Icon }) => (
            <button
              key={id}
              type="button"
              className={`sf-nav-item ${page === id ? "active" : ""}`}
              onClick={() => setPage(id)}
            >
              <Icon size={19} />
              <span>{label}</span>
              {page === id && <ChevronRight size={16} />}
            </button>
          ))}
        </nav>

        <div className="sf-sidebar-bottom">
          <Database size={17} />
          <span>SafEye Surveillance System</span>
        </div>
      </aside>

      <main className="sf-main">
        <header className="sf-topbar">
          <div>
            <span className="sf-kicker">SECURITY OPERATIONS CENTER</span>
            <h1>
              {page === "overview" && "Overview"}
              {page === "workspace" && "AI Surveillance"}
              {page === "people" && "Person Directory"}
              {page === "incidents" && "Incident Center"}
            </h1>
          </div>
          <div className="sf-topbar-status">
            <span className="sf-status-dot" />
            SafEye Workspace
          </div>
        </header>

        {page === "overview" && (
          <div className="sf-content">
            <div className="sf-welcome">
              <div>
                <span className="sf-kicker">SYSTEM OVERVIEW</span>
                <h2>Surveillance intelligence at a glance</h2>
                <p>
                  Camera records, person tracking, and processing history
                  from your SafEye SQL database.
                </p>
              </div>
              <button
                className="sf-primary-button"
                onClick={() => setPage("workspace")}
              >
                Open AI Surveillance <ChevronRight size={17} />
              </button>
            </div>

            {error && <div className="sf-error">{error}</div>}

            <div className="sf-metrics">
              {metrics.map(({ label, value, Icon }) => (
                <div className="sf-metric" key={label}>
                  <div className="sf-metric-icon"><Icon size={20} /></div>
                  <span>{label}</span>
                  <strong>
                    {loading || !summary
                      ? "—"
                      : Number(value ?? 0).toLocaleString()}
                  </strong>
                  <small>SQL database</small>
                </div>
              ))}
            </div>

            <section className="sf-panel">
              <div className="sf-panel-header">
                <div>
                  <h3>Recent Video Sessions</h3>
                  <p>Latest uploaded surveillance recordings</p>
                </div>
                <Video size={20} />
              </div>

              <div className="sf-table-wrap">
                <table className="sf-table">
                  <thead>
                    <tr>
                      <th>Recording</th>
                      <th>Status</th>
                      <th>Frames</th>
                      <th>Duration</th>
                    </tr>
                  </thead>
                  <tbody>
                    {sessions.map((session) => (
                      <tr key={session.video_id}>
                        <td title={session.filename}>
                          {session.filename}
                        </td>
                        <td>
                          <span className="sf-status-tag">
                            {session.status}
                          </span>
                        </td>
                        <td>{session.frames_processed ?? 0}</td>
                        <td>
                          {Number(
                            session.duration_seconds || 0
                          ).toFixed(1)}s
                        </td>
                      </tr>
                    ))}
                    {!loading && sessions.length === 0 && (
                      <tr>
                        <td colSpan={4}>No video sessions available.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>
          </div>
        )}

        {page === "workspace" && <SurveillanceWorkspace />}

        {page === "people" && <PersonDirectory />}

        {page === "incidents" && (
          <div className="sf-content">
            <div className="sf-empty-panel">
              <AlertTriangle size={36} />
              <h2>Incident Center</h2>
              <p>
                Incident review, timestamped evidence, and AI-generated
                alerts will appear here after SQL integration.
              </p>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
