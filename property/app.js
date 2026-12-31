const $ = id => document.getElementById(id), form = $("f");
const store = { get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} } };
const num = v => { const n = parseFloat(String(v).replace(/[^\d.,]/g, "").replace(/,(?=\d{3}(\D|$))/g, "").replace(",", ".")); return Number.isFinite(n) ? n : 0; };
const rand = n => (n < 0 ? "-R" : "R") + Math.round(Math.abs(n)).toString().replace(/\B(?=(\d{3})+$)/g, " ");
// SARS transfer duty bands from 1 April 2025: [starts above, duty so far, rate]
const BANDS = [[13310000, 1241456, .13], [2994800, 106784, .11], [2329300, 53544, .08], [1663800, 13614, .06], [1210000, 0, .03]];
const duty = p => { const b = BANDS.find(([from]) => p > from); return b ? b[1] + (p - b[0]) * b[2] : 0; };
const repay = (loan, rate, years) => { const i = rate / 1200, n = Math.max(1, Math.round(years * 12)); return loan <= 0 ? 0 : i ? loan * i / (1 - (1 + i) ** -n) : loan / n; };
function sums() {
  const v = Object.fromEntries([...new FormData(form)].map(([k, x]) => [k, num(x)]));
  const bond = repay(v.price - v.deposit, v.rate, v.years), other = v.rates + v.care, left = v.pay - v.spend - bond - other;
  $("bond").textContent = rand(bond); $("other").textContent = rand(other); $("total").textContent = rand(bond + other); $("left").textContent = rand(left); $("duty").textContent = rand(duty(v.price));
  const up = repay(v.price - v.deposit, v.rate + 1, v.years) - bond;
  $("say").textContent = (left < 0 ? "On these numbers you would be short every month. Try a lower price, a bigger deposit or less debt first. " : "") + `If the interest rate goes up by 1 percentage point, you would pay about ${rand(up)} more each month.`;
  store.set("first-door-sums", Object.fromEntries(new FormData(form)));
}
for (const [k, x] of Object.entries(store.get("first-door-sums") ?? {})) if (form.elements[k]) form.elements[k].value = x;
form.addEventListener("input", sums); form.addEventListener("submit", e => e.preventDefault()); sums();
const boxes = [...document.querySelectorAll(".check input")], ticks = store.get("first-door-ticks") ?? [];
boxes.forEach((b, i) => { b.checked = !!ticks[i]; b.addEventListener("change", () => store.set("first-door-ticks", boxes.map(x => x.checked))); });
let ask;
addEventListener("beforeinstallprompt", e => { e.preventDefault(); ask = e; $("install").hidden = false; });
$("install").addEventListener("click", async () => { if (!ask) return; ask.prompt(); await ask.userChoice; ask = null; $("install").hidden = true; });
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
