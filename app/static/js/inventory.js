document.addEventListener("DOMContentLoaded", () => {
    const canManage = window.INVENTORY_CAN_MANAGE === true;

    const tableBody = document.getElementById("inventory-table-body");
    const searchInput = document.getElementById("inventory-search");
    const categoryFilter = document.getElementById("category-filter");
    const statusFilter = document.getElementById("status-filter");
    const messageBox = document.getElementById("inventory-message");

    let inventoryItems = [];

    const escapeHtml = (value) => {
        return String(value ?? "").replace(/[&<>"']/g, (character) => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[character]);
    };

    function showMessage(message, type = "success") {
        messageBox.textContent = message;
        messageBox.className = `message ${type}`;

        window.setTimeout(() => {
            messageBox.className = "message";
            messageBox.textContent = "";
        }, 4000);
    }

    async function apiRequest(url, options = {}) {
        const response = await fetch(url, {
            ...options,
            headers: {
                "Content-Type": "application/json",
                ...(options.headers || {})
            }
        });

        const data = await response.json().catch(() => ({}));

        if (!response.ok) {
            throw new Error(data.message || data.error || "Something went wrong");
        }

        return data;
    }

    function updateSummary(summary = {}) {
        document.getElementById("total-items").textContent =
            summary.total_items ?? 0;

        document.getElementById("low-stock").textContent =
            summary.low_stock ?? 0;

        document.getElementById("out-of-stock").textContent =
            summary.out_of_stock ?? 0;

        document.getElementById("in-stock").textContent =
            summary.in_stock ?? 0;
    }

    function updateCategories(categories = []) {
        const selected = categoryFilter.value;

        categoryFilter.innerHTML =
            '<option value="">All Categories</option>';

        categories.forEach((category) => {
            const option = document.createElement("option");
            option.value = category;
            option.textContent = category;
            categoryFilter.appendChild(option);
        });

        if (categories.includes(selected)) {
            categoryFilter.value = selected;
        }
    }

    function statusLabel(status) {
        const labels = {
            in_stock: "In Stock",
            low_stock: "Low Stock",
            out_of_stock: "Out of Stock"
        };

        return labels[status] || "Unknown";
    }

    function renderItems(items) {
        document.getElementById("record-count").textContent =
            `${items.length} item${items.length === 1 ? "" : "s"}`;

        if (!items.length) {
            const columns = canManage ? 8 : 7;

            tableBody.innerHTML = `
                <tr>
                    <td colspan="${columns}" class="empty-state">
                        No inventory items found.
                    </td>
                </tr>
            `;
            return;
        }

        tableBody.innerHTML = items.map((item) => {
            const actions = canManage ? `
                <td>
                    <div class="action-group">
                        <button class="action-button"
                            data-action="edit" data-id="${item.id}">
                            Edit
                        </button>
                        <button class="action-button"
                            data-action="stock" data-id="${item.id}">
                            Stock
                        </button>
                    </div>
                </td>
            ` : "";

            return `
                <tr>
                    <td>
                        <span class="item-name">${escapeHtml(item.item_name)}</span>
                        <span class="item-supplier">
                            ${escapeHtml(item.supplier || "No supplier")}
                        </span>
                    </td>
                    <td>${escapeHtml(item.sku)}</td>
                    <td>${escapeHtml(item.category)}</td>
                    <td>${Number(item.quantity).toLocaleString()}</td>
                    <td>${Number(item.minimum_stock).toLocaleString()}</td>
                    <td>₹${Number(item.unit_cost).toFixed(2)}</td>
                    <td>
                        <span class="status-badge status-${escapeHtml(item.stock_status)}">
                            ${statusLabel(item.stock_status)}
                        </span>
                    </td>
                    ${actions}
                </tr>
            `;
        }).join("");
    }

    async function loadInventory() {
        tableBody.innerHTML = `
            <tr><td colspan="${canManage ? 8 : 7}" class="empty-state">
                Loading inventory...
            </td></tr>
        `;

        const params = new URLSearchParams();

        if (searchInput.value.trim()) {
            params.set("search", searchInput.value.trim());
        }

        if (categoryFilter.value) {
            params.set("category", categoryFilter.value);
        }

        if (statusFilter.value) {
            params.set("status", statusFilter.value);
        }

        try {
            const data = await apiRequest(
                `/api/inventory?${params.toString()}`
            );

            inventoryItems = data.items || [];
            updateSummary(data.summary);
            updateCategories(data.categories);
            renderItems(inventoryItems);
        } catch (error) {
            tableBody.innerHTML = `
                <tr><td colspan="${canManage ? 8 : 7}" class="empty-state">
                    Unable to load inventory.
                </td></tr>
            `;
            showMessage(error.message, "error");
        }
    }

    function openItemModal(item = null) {
        const modal = document.getElementById("inventory-modal");
        const form = document.getElementById("inventory-form");

        form.reset();

        document.getElementById("inventory-id").value = item?.id || "";
        document.getElementById("modal-title").textContent =
            item ? "Edit Inventory Item" : "Add Inventory Item";

        document.getElementById("item-name").value = item?.item_name || "";
        document.getElementById("item-sku").value = item?.sku || "";
        document.getElementById("item-category").value = item?.category || "";
        document.getElementById("item-unit").value = item?.unit || "";
        document.getElementById("item-quantity").value = item?.quantity ?? 0;
        document.getElementById("item-minimum").value =
            item?.minimum_stock ?? 0;
        document.getElementById("item-cost").value = item?.unit_cost ?? 0;
        document.getElementById("item-supplier").value = item?.supplier || "";
        document.getElementById("item-description").value =
            item?.description || "";

        modal.classList.add("open");
    }

    function closeItemModal() {
        document.getElementById("inventory-modal").classList.remove("open");
    }

    function openStockModal(item) {
        document.getElementById("stock-item-id").value = item.id;
        document.getElementById("stock-item-name").textContent =
            `${item.item_name} (${item.unit})`;
        document.getElementById("new-stock-quantity").value = item.quantity;

        document.getElementById("stock-modal").classList.add("open");
    }

    function closeStockModal() {
        document.getElementById("stock-modal").classList.remove("open");
    }

    async function saveItem(event) {
        event.preventDefault();

        const id = document.getElementById("inventory-id").value;

        const payload = {
            item_name: document.getElementById("item-name").value.trim(),
            sku: document.getElementById("item-sku").value.trim(),
            category: document.getElementById("item-category").value.trim(),
            unit: document.getElementById("item-unit").value.trim(),
            quantity: document.getElementById("item-quantity").value,
            minimum_stock: document.getElementById("item-minimum").value,
            unit_cost: document.getElementById("item-cost").value,
            supplier: document.getElementById("item-supplier").value.trim(),
            description: document.getElementById("item-description").value.trim()
        };

        const button = document.getElementById("save-item-button");
        button.disabled = true;
        button.textContent = "Saving...";

        try {
            const url = id
                ? `/api/inventory/${id}`
                : "/api/inventory";

            await apiRequest(url, {
                method: id ? "PUT" : "POST",
                body: JSON.stringify(payload)
            });

            closeItemModal();
            showMessage(
                id ? "Inventory item updated." : "Inventory item added."
            );

            await loadInventory();
        } catch (error) {
            showMessage(error.message, "error");
        } finally {
            button.disabled = false;
            button.textContent = "Save Item";
        }
    }

    async function saveStock(event) {
        event.preventDefault();

        const id = document.getElementById("stock-item-id").value;
        const quantity = document.getElementById("new-stock-quantity").value;

        try {
            await apiRequest(`/api/inventory/${id}/stock`, {
                method: "PATCH",
                body: JSON.stringify({ quantity })
            });

            closeStockModal();
            showMessage("Stock quantity updated.");
            await loadInventory();
        } catch (error) {
            showMessage(error.message, "error");
        }
    }

    if (canManage) {
        document.getElementById("add-item-button")
            .addEventListener("click", () => openItemModal());

        document.getElementById("close-modal-button")
            .addEventListener("click", closeItemModal);

        document.getElementById("cancel-modal-button")
            .addEventListener("click", closeItemModal);

        document.getElementById("inventory-form")
            .addEventListener("submit", saveItem);

        document.getElementById("close-stock-modal")
            .addEventListener("click", closeStockModal);

        document.getElementById("cancel-stock-button")
            .addEventListener("click", closeStockModal);

        document.getElementById("stock-form")
            .addEventListener("submit", saveStock);

        tableBody.addEventListener("click", (event) => {
            const button = event.target.closest("button[data-action]");

            if (!button) {
                return;
            }

            const item = inventoryItems.find(
                (entry) => entry.id === Number(button.dataset.id)
            );

            if (!item) {
                return;
            }

            if (button.dataset.action === "edit") {
                openItemModal(item);
            }

            if (button.dataset.action === "stock") {
                openStockModal(item);
            }
        });
    }

    let searchTimeout;

    searchInput.addEventListener("input", () => {
        window.clearTimeout(searchTimeout);
        searchTimeout = window.setTimeout(loadInventory, 250);
    });

    categoryFilter.addEventListener("change", loadInventory);
    statusFilter.addEventListener("change", loadInventory);

    document.getElementById("reset-filters").addEventListener("click", () => {
        searchInput.value = "";
        categoryFilter.value = "";
        statusFilter.value = "";
        loadInventory();
    });

    loadInventory();
});