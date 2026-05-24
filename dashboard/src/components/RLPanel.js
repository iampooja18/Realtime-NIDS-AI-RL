function RLPanel({ data }) {
  return (
    <div className="card">
      <h3>RL Decision</h3>
      <p>{data.action}</p>
    </div>
  );
}
export default RLPanel;
