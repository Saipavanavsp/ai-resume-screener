export default function Score({ value, label = "Score" }: { value: number; label?: string }) {
  const tier = value >= 75 ? "high" : value >= 50 ? "mid" : "low";
  return (
    <span className={`score score-${tier}`} aria-label={`${label} ${value} out of 100`}>
      {value}
    </span>
  );
}
