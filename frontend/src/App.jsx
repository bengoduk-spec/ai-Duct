import React, { useEffect, useMemo, useRef, useState } from 'react';

const API = 'http://127.0.0.1:8000/api';

export default function App() {
  const [jobId, setJobId] = useState('');
  const [pdfFile, setPdfFile] = useState(null);
  const [pages, setPages] = useState([]);
  const [selectedPage, setSelectedPage] = useState(null);
  const [detections, setDetections] = useState([]);
  const [rows, setRows] = useState([]);
  const [logs, setLogs] = useState('');
  const [imageScale, setImageScale] = useState({ x: 1, y: 1 });
  const imageRef = useRef(null);

  const selectedDetections = useMemo(
    () => detections.filter(d => d.page_index === selectedPage?.page_index),
    [detections, selectedPage]
  );

  function updateImageScale() {
    const img = imageRef.current;
    if (!img || !selectedPage) return;

    setImageScale({
      x: img.clientWidth / selectedPage.width_px,
      y: img.clientHeight / selectedPage.height_px
    });
  }

  useEffect(() => {
    const img = imageRef.current;
    if (!img) return undefined;

    const observer = new ResizeObserver(updateImageScale);
    observer.observe(img);
    window.addEventListener('resize', updateImageScale);

    return () => {
      observer.disconnect();
      window.removeEventListener('resize', updateImageScale);
    };
  }, [selectedPage]);

  async function createJob() {
    const res = await fetch(`${API}/jobs`, { method: 'POST' });
    const data = await res.json();
    setJobId(data.job_id);
  }

  async function uploadPdf() {
    if (!jobId || !pdfFile) return;
    const form = new FormData();
    form.append('file', pdfFile);
    await fetch(`${API}/jobs/${jobId}/upload_pdf`, { method: 'POST', body: form });
  }

  async function convert() {
    const res = await fetch(`${API}/jobs/${jobId}/convert`, { method: 'POST' });
    const data = await res.json();
    setPages(data);
    setSelectedPage(data[0]);
  }

  async function runTakeoff() {
    const page_indexes = pages.map(p => p.page_index);
    const inf = await fetch(`${API}/jobs/${jobId}/run_inference`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ page_indexes, options: { review_threshold: 0.95 } })
    });
    const infData = await inf.json();
    setDetections(infData);

    const tk = await fetch(`${API}/jobs/${jobId}/takeoff`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ detections: infData, user_edits: [] })
    });
    setRows(await tk.json());

    const lg = await fetch(`${API}/jobs/${jobId}/logs`);
    setLogs(await lg.text());
  }

  function color(conf) {
    if (conf < 0.7) return 'red';
    if (conf <= 0.85) return 'orange';
    if (conf > 0.95) return 'green';
    return '#ffd700';
  }

  return (
    <div className="layout">
      <h1>Local AI Ductwork Takeoff</h1>
      <div className="toolbar">
        <button onClick={createJob}>1) Create Job</button>
        <input type="file" accept="application/pdf" onChange={e => setPdfFile(e.target.files?.[0])} />
        <button onClick={uploadPdf}>2) Upload PDF</button>
        <button onClick={convert}>3) Convert</button>
        <button onClick={runTakeoff}>4) Run Takeoff</button>
        <a href={`${API}/jobs/${jobId}/export/csv`} target="_blank">Export CSV</a>
        <a href={`${API}/jobs/${jobId}/export/json`} target="_blank">Export JSON</a>
      </div>
      <p>Job ID: {jobId || 'Not created'}</p>

      <div className="main">
        <aside>
          <h3>Pages</h3>
          {pages.map(p => (
            <button key={p.page_index} onClick={() => setSelectedPage(p)}>
              Page {p.page_index}
            </button>
          ))}
        </aside>

        <section className="viewer">
          <h3>Overlay</h3>
          {selectedPage ? (
            <div className="canvas">
              <img
                ref={imageRef}
                src={`http://127.0.0.1:8000/${selectedPage.image_path.replace(/^.*data\//, 'data/')}`}
                alt="page"
                onLoad={updateImageScale}
              />
              {selectedDetections.map((d, i) => {
                const [x1, y1, x2, y2] = d.bbox;
                return (
                  <div
                    key={i}
                    className="bbox"
                    title={`${d.class} ${d.confidence.toFixed(2)}`}
                    style={{
                      left: x1 * imageScale.x,
                      top: y1 * imageScale.y,
                      width: (x2 - x1) * imageScale.x,
                      height: (y2 - y1) * imageScale.y,
                      borderColor: color(d.confidence)
                    }}
                  />
                );
              })}
            </div>
          ) : <p>No page selected.</p>}
        </section>

        <section>
          <h3>Takeoff Table</h3>
          <table>
            <thead><tr><th>Page</th><th>Type</th><th>Length (mm)</th><th>Conf</th><th>Flags</th></tr></thead>
            <tbody>
              {rows.map((r, idx) => (
                <tr key={idx}><td>{r.page_index}</td><td>{r.item_type}</td><td>{r.length_mm}</td><td>{r.confidence.toFixed(2)}</td><td>{r.flags}</td></tr>
              ))}
            </tbody>
          </table>
          <h3>Logs / reasoning</h3>
          <pre>{logs}</pre>
        </section>
      </div>
    </div>
  );
}
