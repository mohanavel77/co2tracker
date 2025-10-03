
// Tiny chart drawer (line chart)
function drawLineChart(canvasId, labels, values) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const w = canvas.width = canvas.clientWidth;
  const h = canvas.height = 260;

  // padding
  const pad = {l:40, r:10, t:10, b:30};

  // bounds
  const min = Math.min(...values, 0);
  const max = Math.max(...values, 10);
  const range = (max - min) || 1;

  // clear
  ctx.clearRect(0,0,w,h);

  // axes
  ctx.strokeStyle = "#28466a";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(pad.l, pad.t);
  ctx.lineTo(pad.l, h - pad.b);
  ctx.lineTo(w - pad.r, h - pad.b);
  ctx.stroke();

  // grid + labels
  ctx.fillStyle = "#9fb0c3";
  ctx.font = "12px system-ui";
  for (let i=0;i<=4;i++){
    const y = h - pad.b - (i/4)*(h - pad.t - pad.b);
    const val = (min + (i/4)*range).toFixed(0);
    ctx.fillText(val, 8, y+4);
    ctx.strokeStyle = "#173554";
    ctx.beginPath();
    ctx.moveTo(pad.l, y);
    ctx.lineTo(w - pad.r, y);
    ctx.stroke();
  }

  const stepX = (w - pad.l - pad.r) / Math.max(1, (labels.length - 1));
  // line
  ctx.strokeStyle = "#28d7a4";
  ctx.lineWidth = 2;
  ctx.beginPath();
  values.forEach((v, i) => {
    const x = pad.l + i * stepX;
    const y = h - pad.b - ((v - min) / range) * (h - pad.t - pad.b);
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.stroke();

  // dots
  ctx.fillStyle = "#00b3ff";
  values.forEach((v, i) => {
    const x = pad.l + i * stepX;
    const y = h - pad.b - ((v - min) / range) * (h - pad.t - pad.b);
    ctx.beginPath();
    ctx.arc(x, y, 3, 0, Math.PI*2);
    ctx.fill();
  });

  // x labels
  labels.forEach((lab, i) => {
    const x = pad.l + i * stepX;
    ctx.fillStyle = "#9fb0c3";
    ctx.save();
    ctx.translate(x, h - pad.b + 14);
    ctx.rotate(-0.6);
    ctx.fillText(lab, 0, 0);
    ctx.restore();
  });
}
