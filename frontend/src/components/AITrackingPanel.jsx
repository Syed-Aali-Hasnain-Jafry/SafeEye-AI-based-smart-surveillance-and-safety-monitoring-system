import { useEffect, useState } from 'react'
import './AITrackingPanel.css'

const API_URL = '/api'

function AITrackingPanel({ videoFile, onTrackingComplete }) {
  const [status, setStatus] = useState('idle')
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [processedVideoUrl, setProcessedVideoUrl] = useState('')
  const [trackingHistory, setTrackingHistory] = useState([])
  const [totalRecords, setTotalRecords] = useState(0)

  useEffect(() => {
    setStatus('idle')
    setError('')
    setResult(null)
    setProcessedVideoUrl('')
    setTrackingHistory([])
    setTotalRecords(0)
  }, [videoFile])

  function summarizeTracks(records) {
    const people = new Map()

    records.forEach((record) => {
      const id = record.track_id

      if (!people.has(id)) {
        people.set(id, {
          trackId: id,
          firstSeen: record.timestamp_seconds,
          lastSeen: record.timestamp_seconds,
          frames: 0,
          confidenceTotal: 0,
        })
      }

      const person = people.get(id)

      person.firstSeen = Math.min(
        person.firstSeen,
        record.timestamp_seconds
      )

      person.lastSeen = Math.max(
        person.lastSeen,
        record.timestamp_seconds
      )

      person.frames += 1
      person.confidenceTotal += record.confidence
    })

    return Array.from(people.values())
      .sort((a, b) => a.trackId - b.trackId)
  }

  async function startTracking() {
    if (!videoFile) {
      setError('Please select a video first.')
      return
    }

    setError('')
    setResult(null)
    setProcessedVideoUrl('')
    setTrackingHistory([])
    setTotalRecords(0)

    try {
      setStatus('uploading')

      const formData = new FormData()
      formData.append('file', videoFile)

      const uploadResponse = await fetch(
        `${API_URL}/videos/upload`,
        {
          method: 'POST',
          body: formData,
        }
      )

      const uploadData = await uploadResponse.json()

      if (!uploadResponse.ok) {
        throw new Error(uploadData.detail || 'Upload failed.')
      }

      setStatus('processing')

      const processResponse = await fetch(
        `${API_URL}/videos/${uploadData.video_id}/process`,
        {
          method: 'POST',
        }
      )

      const processData = await processResponse.json()

      if (!processResponse.ok) {
        throw new Error(
          processData.detail || 'Video processing failed.'
        )
      }

      setResult(processData)

      const videoUrl =
        `${API_URL}/videos/${uploadData.video_id}/result`

      setProcessedVideoUrl(videoUrl)

      // Retrieve saved tracking records from TinyDB.
      const historyResponse = await fetch(
        `${API_URL}/videos/${uploadData.video_id}/tracks`
      )

      if (!historyResponse.ok) {
        throw new Error('Unable to load tracking history.')
      }

      const historyData = await historyResponse.json()

      const summarizedTracks = summarizeTracks(historyData.tracks)

      setTotalRecords(historyData.total_records)
      setTrackingHistory(summarizedTracks)

      onTrackingComplete(summarizedTracks.length)
      setStatus('completed')
    } catch (err) {
      setError(err.message || 'An unexpected error occurred.')
      setStatus('failed')
    }
  }

  const isProcessing =
    status === 'uploading' || status === 'processing'

  return (
    <section className="ai-tracking-panel">

      <div className="ai-tracking-header">
        <div>
          <h2>AI Person Tracking</h2>
          <p>
            YOLO + ByteTrack with NoSQL tracking history
          </p>
        </div>

        <button
          type="button"
          onClick={startTracking}
          disabled={!videoFile || isProcessing}
        >
          {isProcessing
            ? 'Please Wait...'
            : 'Start AI Tracking'}
        </button>
      </div>

      {status === 'uploading' && (
        <p className="tracking-status">
          Uploading video to SafEye...
        </p>
      )}

      {status === 'processing' && (
        <p className="tracking-status">
          Processing video and saving tracking records...
        </p>
      )}

      {error && (
        <p role="alert" className="tracking-error">
          {error}
        </p>
      )}

      {result && (
        <div className="tracking-summary">
          <div>
            <span>Frames Processed</span>
            <strong>{result.frames_processed}</strong>
          </div>

          <div>
            <span>People in Last Frame</span>
            <strong>{result.last_frame_person_count}</strong>
          </div>

          <div>
            <span>Distinct Track IDs</span>
            <strong>{trackingHistory.length}</strong>
          </div>

          <div>
            <span>Saved Observations</span>
            <strong>{totalRecords}</strong>
          </div>
        </div>
      )}

      {processedVideoUrl && (
        <div className="processed-video">
          <h3>Processed Surveillance Video</h3>

          <video
            key={processedVideoUrl}
            controls
            preload="metadata"
            src={processedVideoUrl}
          >
            Your browser does not support video playback.
          </video>
        </div>
      )}

      {trackingHistory.length > 0 && (
        <div className="tracking-history">
          <h3>Tracking History</h3>

          <p>
            Tracking observations retrieved from the
            SafEye NoSQL database.
          </p>

          <div className="tracking-table-wrapper">
            <table className="tracking-table">
              <thead>
                <tr>
                  <th>Track ID</th>
                  <th>First Seen</th>
                  <th>Last Seen</th>
                  <th>Frames Observed</th>
                  <th>Avg. Confidence</th>
                </tr>
              </thead>

              <tbody>
                {trackingHistory.map((person) => (
                  <tr key={person.trackId}>
                    <td>
                      <span className="track-id">
                        ID {person.trackId}
                      </span>
                    </td>

                    <td>
                      {person.firstSeen.toFixed(2)}s
                    </td>

                    <td>
                      {person.lastSeen.toFixed(2)}s
                    </td>

                    <td>{person.frames}</td>

                    <td>
                      {(
                        person.confidenceTotal /
                        person.frames *
                        100
                      ).toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <p className="tracking-note">
            Track IDs represent detected trajectories in
            this video. They are not verified identities.
          </p>
        </div>
      )}

    </section>
  )
}

export default AITrackingPanel