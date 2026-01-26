const $ = (id) => document.getElementById(id);

function setStatus(msg, isError = false) {
  const el = $("status");
  el.textContent = msg || "";
  el.className = "status" + (isError ? " error" : "");
}

function renderItems(items) {
  const body = $("itemsBody");
  body.innerHTML = "";
  (items || []).forEach((it, idx) => {
    const tr = document.createElement("tr");

    const tdQty = document.createElement("td");
    const qty = document.createElement("input");
    qty.value = it.qty || "";
    qty.dataset.idx = String(idx);
    qty.dataset.field = "qty";
    tdQty.appendChild(qty);

    const tdDesc = document.createElement("td");
    const desc = document.createElement("input");
    desc.value = it.description || "";
    desc.dataset.idx = String(idx);
    desc.dataset.field = "description";
    tdDesc.appendChild(desc);

    const tdUnit = document.createElement("td");
    const unit = document.createElement("input");
    unit.value = it.unit_price || "";
    unit.dataset.idx = String(idx);
    unit.dataset.field = "unit_price";
    tdUnit.appendChild(unit);

    const tdAmt = document.createElement("td");
    const amt = document.createElement("input");
    amt.value = it.amount || "";
    amt.dataset.idx = String(idx);
    amt.dataset.field = "amount";
    tdAmt.appendChild(amt);

    tr.appendChild(tdQty);
    tr.appendChild(tdDesc);
    tr.appendChild(tdUnit);
    tr.appendChild(tdAmt);
    body.appendChild(tr);
  });
}

function readItemsFromTable() {
  const rows = $("itemsBody").querySelectorAll("tr");
  const items = [];
  rows.forEach((tr) => {
    const inputs = tr.querySelectorAll("input");
    const obj = { qty: "", description: "", unit_price: "", amount: "" };
    inputs.forEach((inp) => {
      obj[inp.dataset.field] = inp.value || "";
    });
    // evita filas vacías
    if (obj.qty || obj.description || obj.unit_price || obj.amount) items.push(obj);
  });
  return items;
}

$("btnProcess").addEventListener("click", async () => {
  const file = $("file").files?.[0];
  if (!file) return setStatus("Selecciona una imagen primero.", true);

  setStatus("Procesando OCR...");
  const fd = new FormData();
  fd.append("file", file);

  try {
    const res = await fetch("/api/parse-invoice", { method: "POST", body: fd });
    const data = await res.json();

    if (!res.ok) return setStatus(data?.detail || "Error procesando.", true);

    $("invoice_no").value = data.invoice_no || "";
    $("date").value = data.date || "";
    $("issuer").value = data.issuer || "";
    $("receiver").value = data.receiver || "";
    $("subtotal").value = data.subtotal || "";
    $("iva_pct").value = data.iva_pct || "";
    $("iva_amount").value = data.iva_amount || "";
    $("total").value = data.total || "";
    $("currency").value = data.currency || "EUR";

    renderItems(data.line_items || []);
    setStatus("OK: revisa/corrige y descarga el Excel.");
  } catch (e) {
    setStatus(String(e), true);
  }
});

$("btnAddRow").addEventListener("click", () => {
  const current = readItemsFromTable();
  current.push({ qty: "", description: "", unit_price: "", amount: "" });
  renderItems(current);
});

$("btnDownload").addEventListener("click", async () => {
  setStatus("Generando Excel...");

  const payload = {
    invoice_no: $("invoice_no").value,
    date: $("date").value,
    issuer: $("issuer").value,
    receiver: $("receiver").value,
    subtotal: $("subtotal").value,
    iva_pct: $("iva_pct").value,
    iva_amount: $("iva_amount").value,
    total: $("total").value,
    currency: $("currency").value,
    line_items: readItemsFromTable()
  };

  try {
    const res = await fetch("/api/download-excel", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });

    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      return setStatus(data?.detail || "Error generando Excel.", true);
    }

    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `invoice_${payload.invoice_no || "result"}.xlsx`;
    a.click();
    URL.revokeObjectURL(url);

    setStatus("Excel descargado.");
  } catch (e) {
    setStatus(String(e), true);
  }
});
