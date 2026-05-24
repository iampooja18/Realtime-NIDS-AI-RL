function StatsCards({ data }) {
  return (
    <div className="cards">
      <div className="card">
        Attack: {data.attack}
      </div>
      <div className="card">
        Action: {data.action}
      </div>
      <div className="card">
        Score: {data.anomaly?.toFixed(3)}
      </div>
    </div>
  );
}

export default StatsCards;
