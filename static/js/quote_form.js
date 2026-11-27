/* Cotizador · constructor de cotización: ítems, cálculos e imágenes */
(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    var form = document.getElementById("quote-form");
    if (!form) return;

    var list = document.getElementById("items-list");
    var template = document.getElementById("item-template");
    var dataScript = document.getElementById("quote-data");
    if (!list || !template) return;

    var quote = {};
    try {
      quote = JSON.parse((dataScript && dataScript.textContent) || "{}");
    } catch (error) {
      quote = {};
    }

    var uploadsBase = form.getAttribute("data-uploads") || "/static/uploads/";
    var currencySelect = document.getElementById("currency");
    var globalIvaInput = document.getElementById("global-iva");
    var globalDiscountInput = document.getElementById("global-discount");
    var transportCheckbox = document.getElementById("transport-included");
    var transportFields = document.getElementById("transport-fields");
    var transportAmount = document.getElementById("transport-amount");
    var useToday = document.getElementById("use-today");
    var issueDate = document.getElementById("issue-date");
    var validUntil = document.getElementById("valid-until");
    var clientSelect = document.getElementById("client-select");
    var clientTypeSelect = document.getElementById("client-type");
    var companySelect = document.getElementById("company-select");
    var numberInput = document.getElementById("number");
    var isNewQuote = form.getAttribute("data-is-new") === "1";
    var numberEdited = false;
    var counter = 0;

    var products = [];
    var productsById = {};
    var productsScript = document.getElementById("products-data");
    try {
      products = JSON.parse((productsScript && productsScript.textContent) || "[]");
    } catch (error) {
      products = [];
    }
    if (Array.isArray(products)) {
      products.forEach(function (product) {
        productsById[String(product.id)] = product;
      });
    } else {
      products = [];
    }

    var CURRENCY_DECIMALS = { COP: 0, CLP: 0 };
    var CURRENCY_SYMBOLS = { COP: "$", USD: "US$", EUR: "€", MXN: "$", PEN: "S/", CLP: "$" };

    function currency() {
      return (currencySelect && currencySelect.value) || "COP";
    }

    function decimals() {
      var value = CURRENCY_DECIMALS[currency()];
      return value === undefined ? 2 : value;
    }

    function symbol() {
      return CURRENCY_SYMBOLS[currency()] || "$";
    }

    function formatMoney(value) {
      var amount = Number(value) || 0;
      try {
        return new Intl.NumberFormat("es-CO", {
          style: "currency",
          currency: currency(),
          minimumFractionDigits: decimals(),
          maximumFractionDigits: decimals()
        }).format(amount);
      } catch (error) {
        return "$ " + amount.toFixed(decimals());
      }
    }

    function formatPercent(value) {
      var amount = Number(value) || 0;
      return new Intl.NumberFormat("es-CO", { maximumFractionDigits: 2 }).format(amount) + "%";
    }

    function num(value) {
      var parsed = parseFloat(String(value === undefined || value === null ? "" : value).replace(",", "."));
      return isFinite(parsed) ? parsed : 0;
    }

    function integerQuantity(value) {
      return Math.max(1, Math.round(num(value)));
    }

    function clamp(value, minimum, maximum) {
      return Math.min(maximum, Math.max(minimum, value));
    }

    function rows() {
      return Array.prototype.slice.call(list.querySelectorAll(".item-card"));
    }

    function showImage(row, url) {
      var preview = row.querySelector(".js-image-preview");
      var placeholder = row.querySelector(".upload-placeholder");
      var removeWrap = row.querySelector(".js-remove-image-wrap");
      if (!preview) return;
      preview.src = url;
      preview.hidden = false;
      if (placeholder) placeholder.style.display = "none";
      if (removeWrap) removeWrap.hidden = false;
    }

    function updateIndexes() {
      rows().forEach(function (row, index) {
        var label = row.querySelector(".js-index");
        if (label) label.textContent = index + 1;
      });
    }

    function toggleTarget(row) {
      var select = row.querySelector(".js-target-type");
      var field = row.querySelector(".js-target-name");
      if (!select || !field) return;
      field.hidden = select.value !== "cuenta";
    }

    function populateProductOptions(select) {
      if (!select) return;
      products.forEach(function (product) {
        var option = document.createElement("option");
        option.value = String(product.id);
        var label = product.name || "Producto";
        if (product.sku) label += " · " + product.sku;
        option.textContent = label;
        select.appendChild(option);
      });
    }

    function applyProduct(row, product) {
      if (!product) return;
      var nameInput = row.querySelector('input[name^="item_name_"]');
      var description = row.querySelector('textarea[name^="item_description_"]');
      var price = row.querySelector(".js-price");
      if (nameInput) nameInput.value = product.name || "";
      if (description) description.value = product.description || "";
      if (price) price.value = trimNumber(product.unit_price || 0);

      var manualCheck = row.querySelector(".js-iva-manual");
      var rateInput = row.querySelector(".js-iva");
      if (manualCheck && rateInput) {
        var isManual = product.iva_mode === "manual";
        manualCheck.checked = isManual;
        rateInput.disabled = !isManual;
        rateInput.value = isManual && product.iva_rate !== null && product.iva_rate !== undefined
          ? trimNumber(product.iva_rate)
          : "";
      }
      recalc();
    }

    function bindRow(row) {
      row.querySelectorAll(".js-price, .js-qty, .js-discount, .js-iva").forEach(function (input) {
        input.addEventListener("input", recalc);
      });

      var manual = row.querySelector(".js-iva-manual");
      var rate = row.querySelector(".js-iva");
      if (manual && rate) {
        manual.addEventListener("change", function () {
          rate.disabled = !manual.checked;
          if (manual.checked) {
            if (!rate.value) rate.value = trimNumber(clamp(num(globalIvaInput.value), 0, 100));
            rate.focus();
          }
          recalc();
        });
      }

      var targetSelect = row.querySelector(".js-target-type");
      if (targetSelect) {
        targetSelect.addEventListener("change", function () {
          toggleTarget(row);
        });
      }

      var productSelect = row.querySelector(".js-product-select");
      if (productSelect) {
        productSelect.addEventListener("change", function () {
          applyProduct(row, productsById[productSelect.value]);
        });
      }

      var removeButton = row.querySelector(".js-remove-item");
      if (removeButton) {
        removeButton.addEventListener("click", function () {
          row.remove();
          updateIndexes();
          recalc();
        });
      }

      var fileInput = row.querySelector(".js-image-input");
      var existingInput = row.querySelector(".js-image-existing");
      var removeCheck = row.querySelector(".js-remove-image-wrap input[type='checkbox']");
      var preview = row.querySelector(".js-image-preview");
      var placeholder = row.querySelector(".upload-placeholder");
      var removeWrap = row.querySelector(".js-remove-image-wrap");

      if (fileInput) {
        fileInput.addEventListener("change", function () {
          var file = fileInput.files && fileInput.files[0];
          if (!file) return;
          if (removeCheck) removeCheck.checked = false;
          if (fileInput.files && fileInput.files[0] && fileInput.files[0].size > 8 * 1024 * 1024) {
            window.alert("La imagen supera 8 MB. Usa un archivo más liviano.");
            fileInput.value = "";
            return;
          }
          showImage(row, URL.createObjectURL(file));
        });
      }

      if (removeCheck) {
        removeCheck.addEventListener("change", function () {
          if (removeCheck.checked) {
            if (fileInput) fileInput.value = "";
            if (preview) {
              preview.src = "";
              preview.hidden = true;
            }
            if (placeholder) placeholder.style.display = "";
            removeWrap.hidden = false;
          } else if (existingInput && existingInput.value) {
            showImage(row, uploadsBase + existingInput.value);
          } else {
            removeWrap.hidden = true;
          }
          recalc();
        });
      }
    }

    function trimNumber(value) {
      var number = Number(value);
      if (!isFinite(number)) return "";
      return String(number);
    }

    function addItem(item) {
      counter += 1;
      var uid = String(counter);
      var markup = template.innerHTML.replace(/__UID__/g, uid);
      var holder = document.createElement("div");
      holder.innerHTML = markup.trim();
      var row = holder.firstElementChild;
      list.appendChild(row);

      var field = function (selector) {
        return row.querySelector(selector);
      };

      var productSelect = field('[name="item_product_id_' + uid + '"]');
      populateProductOptions(productSelect);
      if (productSelect && item.product_id) {
        productSelect.value = String(item.product_id);
      }

      field('[name="item_name_' + uid + '"]').value = item.name || "";
      field('[name="item_description_' + uid + '"]').value = item.description || "";
      var targetType = field('[name="item_target_type_' + uid + '"]');
      if (targetType) targetType.value = item.target_type || "cliente";
      var targetName = field('[name="item_target_name_' + uid + '"]');
      if (targetName) targetName.value = item.target_name || "";
      field('[name="item_price_' + uid + '"]').value =
        item.unit_price === undefined || item.unit_price === null ? "0" : trimNumber(item.unit_price);
      field('[name="item_qty_' + uid + '"]').value =
        String(integerQuantity(item.quantity));
      field('[name="item_discount_' + uid + '"]').value =
        item.discount_pct === undefined || item.discount_pct === null ? "0" : trimNumber(item.discount_pct);

      var isManual = item.iva_mode === "manual";
      var manualCheck = field('[name="item_iva_manual_' + uid + '"]');
      var rateInput = field('[name="item_iva_' + uid + '"]');
      manualCheck.checked = isManual;
      rateInput.disabled = !isManual;
      rateInput.value = isManual && item.iva_rate !== undefined && item.iva_rate !== null
        ? trimNumber(item.iva_rate)
        : "";

      var existingInput = field('[name="item_image_existing_' + uid + '"]');
      if (item.image_path) {
        existingInput.value = item.image_path;
        showImage(row, uploadsBase + item.image_path);
      }

      bindRow(row);
      toggleTarget(row);
      updateIndexes();
      recalc();
      return row;
    }

    function transportValue() {
      if (!transportCheckbox || !transportCheckbox.checked) return 0;
      return Math.max(0, num(transportAmount && transportAmount.value));
    }

    function syncTransport() {
      var enabled = !!(transportCheckbox && transportCheckbox.checked);
      if (transportFields) transportFields.hidden = !enabled;
      if (transportAmount) transportAmount.disabled = !enabled;
      recalc();
    }

    function recalc() {
      var globalIva = clamp(num(globalIvaInput && globalIvaInput.value), 0, 100);
      var globalDiscount = clamp(num(globalDiscountInput && globalDiscountInput.value), 0, 100);
      var transport = transportValue();

      var grossTotal = 0;
      var itemDiscounts = 0;
      var subtotal = 0;
      var weighted = 0;

      rows().forEach(function (row) {
        var price = Math.max(0, num(row.querySelector(".js-price").value));
        var quantity = integerQuantity(row.querySelector(".js-qty").value);
        var discountPct = clamp(num(row.querySelector(".js-discount").value), 0, 100);
        var isManual = row.querySelector(".js-iva-manual").checked;
        var rateInput = row.querySelector(".js-iva");
        var rate = isManual ? clamp(num(rateInput.value), 0, 100) : globalIva;

        var gross = price * quantity;
        var discount = (gross * discountPct) / 100;
        var base = gross - discount;
        var total = base * (1 + rate / 100);

        grossTotal += gross;
        itemDiscounts += discount;
        subtotal += base;
        weighted += base * rate;

        var lineTotal = row.querySelector(".js-line-total");
        if (lineTotal) lineTotal.textContent = formatMoney(total);
        var prefix = row.querySelector(".js-currency-symbol");
        if (prefix) prefix.textContent = symbol();
        if (!isManual) rateInput.placeholder = formatPercent(globalIva);
      });

      var discountAmount = (subtotal * globalDiscount) / 100;
      var taxable = subtotal - discountAmount;
      var effectiveRate = subtotal > 0 ? weighted / subtotal : globalIva;
      var iva = (taxable * effectiveRate) / 100;
      var total = taxable + iva + transport;

      setText("sum-gross", formatMoney(grossTotal));
      setText("sum-item-discounts", "- " + formatMoney(itemDiscounts));
      setText("sum-subtotal", formatMoney(subtotal));
      setText("sum-global-discount", "- " + formatMoney(discountAmount));
      setText("sum-taxable", formatMoney(taxable));
      setText("sum-transport", formatMoney(transport));
      setText("sum-iva-rate", formatPercent(effectiveRate));
      setText("sum-iva", formatMoney(iva));
      setText("sum-total", formatMoney(total));

      toggle("row-gross", itemDiscounts > 0.005);
      toggle("row-item-discounts", itemDiscounts > 0.005);
      toggle("row-global-discount", discountAmount > 0.005);
      toggle("row-transport", transport > 0.005);

      document.querySelectorAll(".js-currency-symbol").forEach(function (element) {
        element.textContent = symbol();
      });

      var count = rows().length;
      setText("sum-items-count", count + (count === 1 ? " ítem" : " ítems"));
    }

    function setText(id, value) {
      var element = document.getElementById(id);
      if (element) element.textContent = value;
    }

    function toggle(id, visible) {
      var element = document.getElementById(id);
      if (element) element.hidden = !visible;
    }

    function syncToday() {
      if (!useToday || !issueDate) return;
      if (useToday.checked) {
        issueDate.value = form.getAttribute("data-today") || issueDate.value;
        issueDate.readOnly = true;
        issueDate.classList.add("input-readonly");
      } else {
        issueDate.readOnly = false;
        issueDate.classList.remove("input-readonly");
      }
    }

    if (useToday) {
      useToday.addEventListener("change", syncToday);
    }

    if (issueDate && validUntil) {
      issueDate.addEventListener("change", function () {
        if (validUntil.value && issueDate.value && validUntil.value < issueDate.value) {
          var next = new Date(issueDate.value + "T00:00:00");
          next.setDate(next.getDate() + 15);
          validUntil.value = next.toISOString().slice(0, 10);
        }
      });
    }

    if (currencySelect) currencySelect.addEventListener("change", recalc);
    if (globalIvaInput) globalIvaInput.addEventListener("input", recalc);
    if (globalDiscountInput) globalDiscountInput.addEventListener("input", recalc);
    if (transportCheckbox) transportCheckbox.addEventListener("change", syncTransport);
    if (transportAmount) transportAmount.addEventListener("input", recalc);

    var addButton = document.getElementById("add-item");
    if (addButton) {
      addButton.addEventListener("click", function () {
        var row = addItem({});
        var nameInput = row.querySelector('input[name^="item_name_"]');
        if (nameInput) nameInput.focus();
      });
    }

    if (clientSelect) {
      clientSelect.addEventListener("change", function () {
        var id = clientSelect.value;
        if (!id) return;
        fetch("/clientes/api/" + encodeURIComponent(id), { headers: { Accept: "application/json" } })
          .then(function (response) {
            if (!response.ok) throw new Error("not found");
            return response.json();
          })
          .then(function (client) {
            setValue("client-name", client.name);
            setValue("client-doc", client.doc);
            setValue("client-contact", client.contact);
            setValue("client-email", client.email);
            setValue("client-phone", client.phone);
            setValue("client-address", client.address);
            setValue("client-city", client.city);
            if (clientTypeSelect) {
              clientTypeSelect.value = client.client_type || "juridica";
            }
          })
          .catch(function () {
            /* Silencioso: el usuario puede completar los datos a mano. */
          });
      });
    }

    var sellerSelect = document.getElementById("seller-select");
    if (sellerSelect) {
      sellerSelect.addEventListener("change", function () {
        var id = sellerSelect.value;
        if (!id) return;
        fetch("/vendedores/api/" + encodeURIComponent(id), { headers: { Accept: "application/json" } })
          .then(function (response) {
            if (!response.ok) throw new Error("not found");
            return response.json();
          })
          .then(function (seller) {
            setValue("seller-name", seller.name);
            setValue("seller-role", seller.role);
            setValue("seller-email", seller.email);
            setValue("seller-phone", seller.phone);
          })
          .catch(function () {
            /* Silencioso: el usuario puede completar los datos a mano. */
          });
      });
    }

    function setValue(id, value) {
      var element = document.getElementById(id);
      if (element) element.value = value || "";
    }

    function syncNumberFromCompany() {
      if (!isNewQuote || !companySelect || !numberInput || numberEdited) return;
      var companyId = companySelect.value;
      if (!companyId) return;
      fetch(
        "/configuracion/api/empresas/" +
          encodeURIComponent(companyId) +
          "/consecutivo",
        { headers: { Accept: "application/json" } }
      )
        .then(function (response) {
          return response.ok ? response.json() : null;
        })
        .then(function (data) {
          if (data && data.number && !numberEdited) {
            numberInput.value = data.number;
          }
        })
        .catch(function () {
          /* Si falla, el usuario conserva el número actual. */
        });
    }

    var initialItems = Array.isArray(quote.items) ? quote.items : [];
    if (initialItems.length) {
      initialItems.forEach(function (item) {
        addItem(item);
      });
    } else {
      addItem({});
    }

    syncToday();
    syncTransport();

    if (numberInput) {
      numberInput.addEventListener("input", function () {
        numberEdited = true;
      });
    }
    if (companySelect) {
      companySelect.addEventListener("change", syncNumberFromCompany);
    }
  });
})();
