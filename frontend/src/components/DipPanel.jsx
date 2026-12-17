import { useState } from "react";

export default function DipPanel({ apiBase }) {
  const [file, setFile] = useState(null);
  const [original, setOriginal] = useState(null);
  const [result, setResult] = useState(null);
  const [operation, setOperation] = useState("clahe");
  const [message, setMessage] = useState("");

  async function processImage() {
    if (!file) {
      setMessage("Please select an image first.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    setMessage("Processing image...");

    try {
      const response = await fetch(
        `${apiBase}/dip/process?operation=${operation}`,
        {
          method: "POST",
          body: formData
        }
      );

      if (!response.ok) {
        throw new Error("Image processing failed.");
      }

      const blob = await response.blob();
      setResult(URL.createObjectURL(blob));
      setMessage("Processing completed.");
    } catch (error) {
      setMessage(error.message);
    }
  }

  return (
    <div className="dip-panel">
      <h2>Image Enhancement</h2>

      <input
        type="file"
        accept="image/*"
        onChange={(e) => {
          const selected = e.target.files[0];

          if (selected) {
            setFile(selected);
            setOriginal(URL.createObjectURL(selected));
            setResult(null);
          }
        }}
      />

      <select
        value={operation}
        onChange={(e) => setOperation(e.target.value)}
      >
        <option value="grayscale">Grayscale</option>
        <option value="filter">Noise Reduction</option>
        <option value="custom">Custom Filtering</option>
        <option value="clahe">CLAHE Enhancement</option>
        <option value="edges">Edge Detection</option>
      </select>

      <button onClick={processImage}>
        Process Image
      </button>

      <p>{message}</p>

      <div className="dip-images">
        <div>
          <h3>Original Image</h3>
          {original && <img src={original} alt="Original" />}
        </div>

        <div>
          <h3>Processed Image</h3>
          {result && <img src={result} alt="Processed" />}
        </div>
      </div>
    </div>
  );
}