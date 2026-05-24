function AlertFeed({ alerts }) {
  return (
    <div className="card">
      <h3>Live Alerts</h3>
      {alerts.map((a, i) => (
        <div key={i} style={{color:"red"}}>
          [{a.time}] {a.type} - {a.action}
        </div>
      ))}
    </div>
  );
}

export default AlertFeed;
