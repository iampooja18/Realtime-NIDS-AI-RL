import React from "react";
import { Pie } from "react-chartjs-2";

function AttackDistribution({ data }) {

  const chartData = {
    labels: ["Benign", "Attack"],
    datasets: [
      {
        data: data.attack === "BENIGN" ? [1, 0] : [0, 1],
        backgroundColor: ["green", "red"]
      }
    ]
  };

  return (
    <div className="card">
      <h3>🛑 Attack Distribution</h3>
      <Pie data={chartData} />
    </div>
  );
}

export default AttackDistribution;