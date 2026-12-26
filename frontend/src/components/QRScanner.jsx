import { useEffect, useRef, useState } from "react";
import jsQR from "jsqr";

// reads a QR code from a canvas-drawable picture (video frame or image)
function readQR(source, width, height) {
  if (!width || !height) return null;
  const scale = Math.min(1, 1200 / Math.max(width, height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  const context = canvas.getContext("2d");
  context.fillStyle = "#fff";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.drawImage(source, 0, 0, canvas.width, canvas.height);
  const pixels = context.getImageData(0, 0, canvas.width, canvas.height);
  return jsQR(pixels.data, pixels.width, pixels.height)?.data ?? null;
}

// Scan with the camera, or from a saved picture of the QR code.
export default function QRScanner({ onResult }) {
  const [cameraOn, setCameraOn] = useState(false);
  const [error, setError] = useState("");

  async function handleFile(event) {
    const file = event.target.files[0];
    event.target.value = ""; // so the same file can be chosen again
    if (!file) return;
    setError("");
    try {
      const picture = await createImageBitmap(file);
      const text = readQR(picture, picture.width, picture.height);
      if (text) onResult(text);
      else setError("No QR code found in that picture");
    } catch {
      setError("That file is not a picture");
    }
  }

  return (
    <>
      <div className="actions">
        <button type="button" onClick={() => setCameraOn(!cameraOn)}>
          {cameraOn ? "Stop camera" : "Scan with camera"}
        </button>
      </div>
      {cameraOn && (
        <Camera
          onResult={(text) => {
            setCameraOn(false);
            onResult(text);
          }}
          onError={(message) => {
            setCameraOn(false);
            setError(message);
          }}
        />
      )}
      <label>
        Or choose a picture of the QR code
        <input type="file" accept="image/*" onChange={handleFile} />
      </label>
      {error && <p className="error">{error}</p>}
    </>
  );
}

function Camera({ onResult, onError }) {
  const video = useRef(null);
  const callbacks = useRef({ onResult, onError });

  useEffect(() => {
    callbacks.current = { onResult, onError };
  });

  useEffect(() => {
    let stream = null;
    let timer = null;
    let stopped = false;

    async function start() {
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: "environment" },
        });
        if (stopped) {
          stream.getTracks().forEach((track) => track.stop());
          return;
        }
        video.current.srcObject = stream;
        await video.current.play();
        if (stopped) return;
        timer = setInterval(() => {
          const element = video.current;
          const text = readQR(element, element.videoWidth, element.videoHeight);
          if (text) {
            clearInterval(timer);
            callbacks.current.onResult(text);
          }
        }, 300);
      } catch {
        if (!stopped) callbacks.current.onError("Could not open the camera");
      }
    }
    start();

    return () => {
      stopped = true;
      clearInterval(timer);
      stream?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  return <video ref={video} muted playsInline style={{ width: "100%", maxWidth: "360px" }} />;
}
