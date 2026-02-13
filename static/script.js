// ---------------- ADD NEW ITEM ROW ----------------
function addItem() {
    const container = document.getElementById("itemContainer");

    const row = document.createElement("div");
    row.classList.add("item-row");

    row.innerHTML = `
        <input type="text" name="product_name" placeholder="Product Name" oninput="updatePreview()">
        <input type="text" name="hsn" placeholder="HSN" oninput="updatePreview()">
        <input type="number" name="units" placeholder="Units" oninput="updatePreview()">
        <input type="number" name="unit_price" placeholder="Unit Price" step="0.01" oninput="updatePreview()">
    `;

    container.appendChild(row);
}

// ---------------- FILL CUSTOMER ----------------
function fillCustomer() {
    const select = document.getElementById("customerSelect");
    if (!select.value) return;

    const data = JSON.parse(select.value);

    document.querySelector("input[name='customer_name']").value = data[1];
    document.querySelector("textarea[name='customer_address']").value = data[2];
    document.querySelector("input[name='state']").value = data[3];
    document.querySelector("input[name='state_code']").value = data[4];
    document.querySelector("input[name='customer_gst']").value = data[5];

    updatePreview();
}

// ---------------- LIVE PREVIEW ----------------
function updatePreview() {

    // CUSTOMER DETAILS
    document.getElementById("p_name").innerText =
        document.querySelector("input[name='customer_name']").value || "—";

    document.getElementById("p_address").innerText =
        document.querySelector("textarea[name='customer_address']").value || "—";

    document.getElementById("p_state").innerText =
        document.querySelector("input[name='state']").value || "—";

    document.getElementById("p_state_code").innerText =
        document.querySelector("input[name='state_code']").value || "—";

    document.getElementById("p_gst").innerText =
        document.querySelector("input[name='customer_gst']").value || "—";

    // ITEMS
    const rows = document.querySelectorAll(".item-row");
    let itemsHTML = "";
    let subtotal = 0;

    rows.forEach(row => {
        const product = row.querySelector("input[name='product_name']").value;
        const hsn = row.querySelector("input[name='hsn']").value;
        const units = parseFloat(row.querySelector("input[name='units']").value) || 0;
        const price = parseFloat(row.querySelector("input[name='unit_price']").value) || 0;

        if (product.trim() !== "") {
            const total = units * price;
            subtotal += total;

            itemsHTML += `
                ${product} (HSN: ${hsn}) — ${units} × ₹${price} = ₹${total}<br>
            `;
        }
    });

    document.getElementById("p_items").innerHTML = itemsHTML || "—";
    document.getElementById("p_subtotal").innerText = "₹" + subtotal.toFixed(2);

    // TAXES
    let cgst = parseFloat(document.querySelector("input[name='cgst_percent']").value) || 0;
    let sgst = parseFloat(document.querySelector("input[name='sgst_percent']").value) || 0;
    let igst = parseFloat(document.querySelector("input[name='igst_percent']").value) || 0;

    let cgst_val = subtotal * (cgst / 100);
    let sgst_val = subtotal * (sgst / 100);
    let igst_val = subtotal * (igst / 100);

    document.getElementById("p_cgst").innerText = "₹" + cgst_val.toFixed(2);
    document.getElementById("p_sgst").innerText = "₹" + sgst_val.toFixed(2);
    document.getElementById("p_igst").innerText = "₹" + igst_val.toFixed(2);

    let grand = subtotal + cgst_val + sgst_val + igst_val;
    document.getElementById("p_total").innerText = "₹" + grand.toFixed(2);
}
