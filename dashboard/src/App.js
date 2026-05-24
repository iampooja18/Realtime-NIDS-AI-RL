import React, { useEffect, useMemo, useState } from "react";

const WS_URL = "ws://127.0.0.1:8000/ws/alerts";

export default function App() {
  const [alerts, setAlerts] = useState([]);
  const [packets, setPackets] = useState(0);
  const [threats, setThreats] = useState(0);
  const [score, setScore] = useState("0.000");
  const [status, setStatus] = useState("LIVE");

  // Dynamic attack distribution
  const [attackStats, setAttackStats] = useState({
    DDoS: 0,
    "Port Scan": 0,
    Probe: 0,
    "Brute Force": 0,
    Infiltration: 0,
  });

  // Dynamic timeline
  const [timeline, setTimeline] = useState([]);

  useEffect(() => {
    let ws = null;
    let reconnectTimer = null;

    const connect = () => {
      ws = new WebSocket(WS_URL);

      ws.onopen = () => {
        console.log("✅ WebSocket Connected");
        setStatus("LIVE");
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);

          console.log("ALERT:", data);

          // =========================
          // ALERT FEED
          // =========================
          setAlerts((prev) => [data, ...prev].slice(0, 8));

          // =========================
          // PACKET COUNTER
          // =========================
          setPackets((prev) => prev + 1);

          // =========================
          // SCORE
          // =========================
          const newScore = Number(data.ae_score || 0);
          setScore(newScore.toFixed(3));

          // =========================
          // THREAT DETECTION
          // =========================
          const isThreat =
            data.verdict?.includes("ATTACK") ||
            data.verdict?.includes("SUSPICIOUS");

          if (isThreat) {
            setThreats((prev) => prev + 1);
          }

          // =========================
          // ATTACK DISTRIBUTION
          // =========================
          const attackType = data.cnn_class || "Unknown";

          setAttackStats((prev) => ({
            ...prev,
            [attackType]: (prev[attackType] || 0) + 1,
          }));

          // =========================
          // TIMELINE GRAPH
          // =========================
          setTimeline((prev) => [
            ...prev.slice(-24),
            {
              value: Math.min(newScore * 2, 100),
              attack: isThreat,
            },
          ]);
        } catch (err) {
          console.log("WS Parse Error:", err);
        }
      };

      ws.onerror = (err) => {
        console.log("WS ERROR:", err);
      };

      ws.onclose = () => {
        console.log("❌ WebSocket Closed");

        setStatus("RECONNECTING");

        reconnectTimer = setTimeout(() => {
          connect();
        }, 3000);
      };
    };

    connect();

    return () => {
      if (reconnectTimer) clearTimeout(reconnectTimer);

      if (ws) ws.close();
    };
  }, []);

  // =========================
  // TOP ATTACKS
  // =========================
  const sortedAttacks = useMemo(() => {
    return Object.entries(attackStats)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 5);
  }, [attackStats]);

  return (
    <div
      style={{
        background: "#020817",
        minHeight: "100vh",
        color: "white",
        padding: "22px",
        fontFamily: "monospace",
      }}
    >
      {/* HEADER */}

      <div
        style={{
          border: "1px solid #0f172a",
          background: "#031225",
          padding: "18px",
          borderRadius: "16px",
          marginBottom: "18px",
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
          }}
        >
          <div>
            <span
              style={{
                color: "#00e5ff",
                fontSize: "42px",
                fontWeight: "bold",
              }}
            >
              REALTIME AI-NIDS
            </span>

            <span
              style={{
                marginLeft: "18px",
                color: "#64748b",
                fontSize: "16px",
              }}
            >
              RL + ANOMALY ENGINE
            </span>
          </div>

          <div
            style={{
              color: "#00ff88",
              fontWeight: "bold",
              fontSize: "18px",
            }}
          >
            ● {status} MONITOR
          </div>
        </div>
      </div>

      {/* TOP CARDS */}

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(3,1fr)",
          gap: "18px",
          marginBottom: "18px",
        }}
      >
        <Card
          title="PACKETS / SEC"
          value={packets}
          color="#00e5ff"
          subtitle="Realtime traffic"
        />

        <Card
          title="THREATS DETECTED"
          value={threats}
          color="#ff4d4d"
          subtitle="Detected attacks"
        />

        <Card
          title="ANOMALY SCORE"
          value={score}
          color="#ffb300"
          subtitle="Autoencoder score"
        />
      </div>

      {/* MAIN GRID */}

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr 1.4fr",
          gap: "18px",
        }}
      >
        {/* TIMELINE */}

        <Panel title="ATTACK TIMELINE">
          <div
            style={{
              display: "flex",
              alignItems: "end",
              height: "250px",
              gap: "7px",
              marginTop: "20px",
            }}
          >
            {timeline.map((item, i) => (
              <div
                key={i}
                style={{
                  width: "14px",
                  height: `${item.value}px`,
                  background: item.attack ? "#ff4d4d" : "#00e5ff",
                  borderRadius: "4px",
                  transition: "0.3s",
                }}
              />
            ))}
          </div>
        </Panel>

        {/* ATTACK DISTRIBUTION */}

        <Panel title="ATTACK DISTRIBUTION">
          {sortedAttacks.map(([name, value], index) => (
            <AttackBar
              key={index}
              label={name}
              value={Math.min(value * 10, 100)}
              count={value}
              color={
                index === 0
                  ? "#ff4d4d"
                  : index === 1
                  ? "#ffb300"
                  : index === 2
                  ? "#ffe600"
                  : index === 3
                  ? "#d946ef"
                  : "#00e5ff"
              }
            />
          ))}
        </Panel>

        {/* LIVE ALERT FEED */}

        <Panel title="LIVE ALERT FEED">
          <div style={{ marginTop: "10px" }}>
            {alerts.length === 0 && (
              <div style={{ color: "#64748b" }}>
                Waiting for alerts...
              </div>
            )}

            {alerts.map((alert, index) => (
              <div
                key={index}
                style={{
                  background: "#081528",
                  border: "1px solid #0f172a",
                  borderRadius: "12px",
                  padding: "12px",
                  marginBottom: "12px",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                  }}
                >
                  <span
                    style={{
                      color: alert.verdict?.includes("ATTACK")
                        ? "#ff4d4d"
                        : "#ffb300",
                      fontWeight: "bold",
                    }}
                  >
                    {alert.verdict}
                  </span>

                  <span style={{ color: "#64748b" }}>
                    {Number(alert.cnn_confidence || 0).toFixed(2)}
                  </span>
                </div>

                <div
                  style={{
                    marginTop: "8px",
                    color: "#cbd5e1",
                    fontSize: "13px",
                  }}
                >
                  {alert.src_ip} → {alert.dst_ip}
                </div>

                <div
                  style={{
                    marginTop: "6px",
                    color: "#00e5ff",
                    fontSize: "12px",
                  }}
                >
                  {alert.cnn_class}
                </div>
              </div>
            ))}
          </div>
        </Panel>
      </div>
    </div>
  );
}

function Card({ title, value, subtitle, color }) {
  return (
    <div
      style={{
        background: "#031225",
        border: "1px solid #12304d",
        borderRadius: "16px",
        padding: "24px",
      }}
    >
      <div
        style={{
          color: "#64748b",
          fontSize: "14px",
          marginBottom: "14px",
        }}
      >
        {title}
      </div>

      <div
        style={{
          fontSize: "56px",
          color,
          fontWeight: "bold",
        }}
      >
        {value}
      </div>

      <div
        style={{
          marginTop: "8px",
          color: "#64748b",
          fontSize: "13px",
        }}
      >
        {subtitle}
      </div>
    </div>
  );
}

function Panel({ title, children }) {
  return (
    <div
      style={{
        background: "#031225",
        border: "1px solid #12304d",
        borderRadius: "16px",
        padding: "20px",
        minHeight: "420px",
      }}
    >
      <div
        style={{
          color: "#64748b",
          marginBottom: "12px",
          fontSize: "15px",
          letterSpacing: "1px",
        }}
      >
        {title}
      </div>

      {children}
    </div>
  );
}

function AttackBar({ label, value, color, count }) {
  return (
    <div style={{ marginBottom: "22px" }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          marginBottom: "7px",
        }}
      >
        <span>{label}</span>
        <span>{count}</span>
      </div>

      <div
        style={{
          width: "100%",
          height: "12px",
          background: "#0f172a",
          borderRadius: "999px",
        }}
      >
        <div
          style={{
            width: `${value}%`,
            height: "100%",
            background: color,
            borderRadius: "999px",
            transition: "0.4s",
          }}
        />
      </div>
    </div>
  );
}