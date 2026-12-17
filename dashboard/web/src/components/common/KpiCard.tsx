interface KpiCardProps {
  label: string;
  value: string;
  unit?: string;
  note?: string;
}

export function KpiCard({ label, value, unit, note }: KpiCardProps) {
  return (
    <article className="kpi-card">
      <span className="kpi-label">{label}</span>
      <div className="kpi-value-row">
        <span className="kpi-value">{value}</span>
        {unit ? <span className="kpi-unit">{unit}</span> : null}
      </div>
      {note ? <p className="kpi-note">{note}</p> : null}
    </article>
  );
}
