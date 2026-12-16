import { useMemo } from "react";
import { ArrowDownRight, ArrowUpRight, Minus } from "lucide-react";
import type { MetricRow } from "../types";

const LABELS: Record<string, string> = {
  Accuracy: "Exactitude pixel",
  Dice_WT: "Dice · tumeur entière (WT)",
  Dice_TC: "Dice · cœur tumoral (TC)",
  Dice_ET: "Dice · tumeur rehaussée (ET)",
  IoU_WT: "IoU · tumeur entière (WT)",
  IoU_TC: "IoU · cœur tumoral (TC)",
  IoU_ET: "IoU · tumeur rehaussée (ET)",
  Sensitivity_WT: "Sensibilité · WT",
  Sensitivity_TC: "Sensibilité · TC",
  Sensitivity_ET: "Sensibilité · ET",
};

const FEATURED_METRICS = ["Dice_WT", "Dice_TC", "Dice_ET", "IoU_WT"];

function percentage(value: number): string {
  return `${(value * 100).toFixed(1)} %`;
}

export default function MetricComparison({
  metrics,
  testPatientCount,
}: {
  metrics: MetricRow[];
  testPatientCount: number;
}) {
  const featured = useMemo(
    () => FEATURED_METRICS.map((key) => metrics.find((row) => row.metric === key)).filter(
      (row): row is MetricRow => Boolean(row),
    ),
    [metrics],
  );

  return (
    <section className="panel results-panel" aria-labelledby="results-title">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">Évaluation expérimentale</span>
          <h2 id="results-title">Repères de performance</h2>
        </div>
        <span className="sample-chip">Test · {testPatientCount} patients communs</span>
      </div>

      <div className="chart-legend" aria-label="Légende du graphique">
        <span><i className="legend-dot cnn" /> CNN 2D</span>
        <span><i className="legend-dot unet" /> U-Net 2D</span>
      </div>

      <div className="metric-chart">
        {featured.map((row) => (
          <div className="metric-row" key={row.metric}>
            <div className="metric-row-title">
              <span>{LABELS[row.metric] ?? row.metric}</span>
              <strong>{percentage(row.unet_2d)}</strong>
            </div>
            <div
              className="metric-bars"
              role="img"
              aria-label={`${LABELS[row.metric] ?? row.metric}: CNN ${percentage(row.cnn_2d)}, U-Net ${percentage(row.unet_2d)}`}
            >
              <div className="bar-track">
                <span className="bar-fill cnn" style={{ width: `${row.cnn_2d * 100}%` }} />
              </div>
              <div className="bar-track">
                <span className="bar-fill unet" style={{ width: `${row.unet_2d * 100}%` }} />
              </div>
            </div>
          </div>
        ))}
      </div>

      <details className="metrics-details">
        <summary>Afficher les 10 métriques</summary>
        <div className="table-scroll">
          <table className="metrics-table">
            <thead>
              <tr><th>Métrique</th><th>CNN 2D</th><th>U-Net 2D</th><th>Écart</th></tr>
            </thead>
            <tbody>
              {metrics.map((row) => {
                const delta = row.unet_2d - row.cnn_2d;
                const Icon = delta > 0.00001 ? ArrowUpRight : delta < -0.00001 ? ArrowDownRight : Minus;
                return (
                  <tr key={row.metric}>
                    <th scope="row">{LABELS[row.metric] ?? row.metric}</th>
                    <td>{percentage(row.cnn_2d)}</td>
                    <td>{percentage(row.unet_2d)}</td>
                    <td className={delta > 0 ? "delta positive" : delta < 0 ? "delta negative" : "delta"}>
                      <Icon size={15} aria-hidden="true" />
                      {delta > 0 ? "+" : ""}{(delta * 100).toFixed(1)} pts
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="table-note">
          Moyennes par patient. Les sensibilités ET non définies sont exclues de la moyenne.
        </p>
      </details>

      <p className="chart-footnote">
        Scores issus des CSV du projet, sur le jeu de test BraTS 2019. L’accuracy est influencée
        par la proportion élevée de fond et ne suffit pas à évaluer une segmentation tumorale.
      </p>
    </section>
  );
}
