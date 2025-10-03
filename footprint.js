
async function loadFootprint(){
  const res = await fetch('/api/footprint');
  if(!res.ok) return;
  const data = await res.json();
  const labels = data.map(d => d.date.slice(5));
  const values = data.map(d => d.co2_kg);
  drawLineChart('fpChart', labels, values);
}
document.addEventListener("DOMContentLoaded", loadFootprint);
