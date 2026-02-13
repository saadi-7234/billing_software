// =========================
// UPDATE CUSTOMER INFO
// =========================
function updatePreview() {
    document.getElementById("p_name").innerText =
        document.getElementById("customer_name").value || "—";

    document.getElementById("p_address").innerText =
        document.getElementById("customer_address").value || "—";

    document.getElementById("p_state").innerText =
        document.getElementById("state").value || "—";

    document.getElementById("p_state_code").innerText =
        document.getElementById("state_code").value || "—";

    document.getElementById("p_gst").innerText =
        document.getElementById("customer_gst").value || "—";

    updateItems();
}


// =========================
// ADD ITEM ROW
// =========================
function addItem() {
    const container = document.getElementById("itemContainer");

    const row = document.createElement("div");
    row.classList.add("item-row");

    row.innerHTML = `
        <input type="text" name="product_name" placeholder="Product Name" class="glass-input" oninput="updateItems()">
        <input type="text" name="hsn" placeholder="HSN" class="glass-input" oninput="updateItems()">
        <input type="number" name="units" placeholder="Units" class="glass-input" oninput="updateItems()">
        <input type="number" name="unit_price" placeholder="Unit Price" class="glass-input" oninput="updateItems()">
    `;

    container.appendChild(row);
}


// =========================
// UPDATE ITEMS + TOTALS
// =========================
function updateItems() {
    let rows = document.querySelectorAll(".item-row");

    let subtotal = 0;
    let html = "";

    rows.forEach(row => {
        let name = row.querySelector("input[name='product_name']").value;
        let hsn = row.querySelector("input[name='hsn']").value;

        let units = parseFloat(row.querySelector("input[name='units']").value) || 0;
        let price = parseFloat(row.querySelector("input[name='unit_price']").value) || 0;

        let total = units * price;
        subtotal += total;

        if (name) {
            html += `${name} (HSN: ${hsn}) — ${units} × ₹${price} = ₹${total}<br>`;
        }
    });

    document.getElementById("p_items").innerHTML = html || "—";

    document.getElementById("p_subtotal").innerText = subtotal.toFixed(2);

    updateTotals();
}


// =========================
// TAX CALCULATIONS
// =========================
function updateTotals() {
    let subtotal = parseFloat(document.getElementById("p_subtotal").innerText) || 0;

    let cgst = parseFloat(document.getElementById("cgst_percent").value) || 0;
    let sgst = parseFloat(document.getElementById("sgst_percent").value) || 0;
    let igst = parseFloat(document.getElementById("igst_percent").value) || 0;

    let cgst_amt = subtotal * cgst / 100;
    let sgst_amt = subtotal * sgst / 100;
    let igst_amt = subtotal * igst / 100;

    let grand_total = subtotal + cgst_amt + sgst_amt + igst_amt;

    document.getElementById("p_cgst").innerText = cgst_amt.toFixed(2);
    document.getElementById("p_sgst").innerText = sgst_amt.toFixed(2);
    document.getElementById("p_igst").innerText = igst_amt.toFixed(2);
    document.getElementById("p_total").innerText = grand_total.toFixed(2);
}


// =========================
// AUTOFILL CUSTOMER
// =========================
function fillCustomer() {
    let s = document.getElementById("customerSelect");
    if (!s.value) return;

    let c = JSON.parse(s.value);

    document.getElementById("customer_name").value = c[1];
    document.getElementById("customer_address").value = c[2];
    document.getElementById("state").value = c[3];
    document.getElementById("state_code").value = c[4];
    document.getElementById("customer_gst").value = c[5];

    updatePreview();
}

// Add New Item Row
function addItem() {
    const container = document.getElementById("itemContainer");

    const row = document.createElement("div");
    row.classList.add("item-row");

    row.innerHTML = `
        <input type="text" name="product_name" placeholder="Product Name" oninput="updatePreview()">
        <input type="text" name="hsn" placeholder="HSN" oninput="updatePreview()">
        <input type="number" name="units" placeholder="Units" oninput="updatePreview()">
        <input type="number" name="unit_price" placeholder="Unit Price" oninput="updatePreview()">
    `;

    container.appendChild(row);
    updatePreview();
}


// Fill Customer from Dropdown
function fillCustomer() {
    const select = document.getElementById("customerSelect");
    if (!select.value) return;

    const c = JSON.parse(select.value);

    document.querySelector("input[name='customer_name']").value = c[1];
    document.querySelector("textarea[name='customer_address']").value = c[2];
    document.querySelector("input[name='state']").value = c[3];
    document.querySelector("input[name='state_code']").value = c[4];
    document.querySelector("input[name='customer_gst']").value = c[5];

    updatePreview();
}


// MAIN LIVE PREVIEW FUNCTION
function updatePreview() {
    // Invoice No
    let today = new Date();
    const year = today.getFullYear();
    const month = ("0" + (today.getMonth() + 1)).slice(-2);

    document.getElementById("prev_inv_no").innerText =
        `FGA/INV/${year}/${month}/---`;

    // Date
    document.getElementById("prev_date").innerText =
        today.toLocaleDateString("en-IN");

    // Customer Info
    document.getElementById("prev_name").innerText =
        document.querySelector("input[name='customer_name']").value || "—";

    document.getElementById("prev_address").innerText =
        document.querySelector("textarea[name='customer_address']").value || "—";

    document.getElementById("prev_state").innerText =
        document.querySelector("input[name='state']").value || "—";

    document.getElementById("prev_state_code").innerText =
        document.querySelector("input[name='state_code']").value || "—";

    document.getElementById("prev_gst").innerText =
        document.querySelector("input[name='customer_gst']").value || "—";


    // ITEMS LIST
    let rows = document.querySelectorAll(".item-row");
    let items_html = "";
    let subtotal = 0;

    rows.forEach(r => {
        let p = r.querySelector("input[name='product_name']").value;
        let h = r.querySelector("input[name='hsn']").value;
        let u = parseFloat(r.querySelector("input[name='units']").value) || 0;
        let up = parseFloat(r.querySelector("input[name='unit_price']").value) || 0;

        if (p.trim() !== "" || u > 0) {
            let line_total = u * up;
            subtotal += line_total;

            items_html += `
                <p>${p} (HSN: ${h}) — ${u} × ₹${up} = ₹${line_total.toFixed(2)}</p>
            `;
        }
    });

    document.getElementById("prev_items").innerHTML = items_html || "—";


    // TAXES
    let cgst_p = parseFloat(document.querySelector("input[name='cgst_percent']").value) || 0;
    let sgst_p = parseFloat(document.querySelector("input[name='sgst_percent']").value) || 0;
    let igst_p = parseFloat(document.querySelector("input[name='igst_percent']").value) || 0;

    let cgst_amt = subtotal * cgst_p / 100;
    let sgst_amt = subtotal * sgst_p / 100;
    let igst_amt = subtotal * igst_p / 100;

    let total = subtotal + cgst_amt + sgst_amt + igst_amt;

    document.getElementById("prev_subtotal").innerText = subtotal.toFixed(2);
    document.getElementById("prev_cgst_amt").innerText = cgst_amt.toFixed(2);
    document.getElementById("prev_sgst_amt").innerText = sgst_amt.toFixed(2);
    document.getElementById("prev_igst_amt").innerText = igst_amt.toFixed(2);
    document.getElementById("prev_total").innerText = total.toFixed(2);
}
