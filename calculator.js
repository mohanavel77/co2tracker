
// Client-side energy calculator
const applianceDB = {
  "LED Bulb (9W)": 9,
  "Fan (60W)": 60,
  "TV (120W)": 120,
  "Fridge (150W)": 150,
  "Laptop (65W)": 65,
  "AC - 1.5 Ton (1500W)": 1500,
  "Washing Machine (500W)": 500
};

function addRow(){
  const tbody = document.querySelector("#appliance-rows");
  const tr = document.createElement("tr");
  tr.innerHTML = `
    <td>
      <select class="appl">
        ${Object.keys(applianceDB).map(k => `<option value="${k}">${k}</option>`).join("")}
      </select>
    </td>
    <td><input type="number" class="qty" value="1" min="1"></td>
    <td><input type="number" class="hours" value="1" min="0" step="0.5"></td>
    <td class="kwh small">0</td>
    <td><button class="btn secondary remove">Remove</button></td>
  `;
  tbody.appendChild(tr);
  recalc();
}

function recalc(){
  const rate = parseFloat(document.querySelector("#rate").value || "8");
  let totalKwh = 0;
  document.querySelectorAll("#appliance-rows tr").forEach(tr => {
    const appl = tr.querySelector(".appl").value;
    const qty = parseFloat(tr.querySelector(".qty").value || "0");
    const hours = parseFloat(tr.querySelector(".hours").value || "0");
    const watts = applianceDB[appl] || 0;
    const kwh = (watts * qty * hours) / 1000.0;
    totalKwh += kwh;
    tr.querySelector(".kwh").textContent = kwh.toFixed(2);
  });
  document.querySelector("#total-kwh").textContent = totalKwh.toFixed(2);
  document.querySelector("#total-cost").textContent = (totalKwh * rate).toFixed(2);
}

document.addEventListener("click", (e)=>{
  if(e.target.matches(".remove")){
    e.target.closest("tr").remove();
    recalc();
  }
});
document.addEventListener("input", (e)=>{
  if(e.target.matches("select, input")) recalc();
});
document.addEventListener("DOMContentLoaded", ()=>{
  addRow(); addRow();
});
