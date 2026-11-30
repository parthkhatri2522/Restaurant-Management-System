document.addEventListener("DOMContentLoaded", () => {
    const canManage = Boolean(window.EXPENSE_CAN_MANAGE);
    const apiUrl = "/api/expenses";

    const form = document.getElementById("expense-form");
    const tableBody = document.getElementById("expense-table-body");
    const alertBox = document.getElementById("expense-alert");

    const currency = value =>
        new Intl.NumberFormat("en-IN", {
            style: "currency",
            currency: "INR"
        }).format(Number(value || 0));

    const escapeHTML = value =>
        String(value ?? "").replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[char]);

    function showAlert(message, type = "success") {
        alertBox.textContent = message;
        alertBox.className = `expense-alert ${type}`;
        alertBox.hidden = false;

        window.setTimeout(() => {
            alertBox.hidden = true;
        }, 3500);
    }

    async function apiRequest(url, options = {}) {
        const response = await fetch(url, {
            ...options,
            headers: {
                "Content-Type": "application/json",
                ...(options.headers || {})
            }
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Request failed");
        }

        return data;
    }

    function getFilters() {
        const params = new URLSearchParams();

        const search = document.getElementById("expense-search").value.trim();
        const category = document.getElementById("filter-category").value;
        const start = document.getElementById("filter-start-date").value;
        const end = document.getElementById("filter-end-date").value;

        if (search) params.set("search", search);
        if (category) params.set("category", category);
        if (start) params.set("start_date", start);
        if (end) params.set("end_date", end);

        return params.toString();
    }

    function renderExpenses(expenses) {
        if (!expenses.length) {
            tableBody.innerHTML = `
                <tr><td colspan="${canManage ? 7 : 6}">
                    No expense records found.
                </td></tr>`;
            return;
        }

        tableBody.innerHTML = expenses.map(expense => `
            <tr>
                <td>${escapeHTML(expense.expense_date)}</td>
                <td>${escapeHTML(expense.title)}</td>
                <td>${escapeHTML(expense.category)}</td>
                <td>${escapeHTML(expense.vendor || "—")}</td>
                <td>${escapeHTML(expense.payment_method)}</td>
                <td>${currency(expense.amount)}</td>
                ${canManage ? `
                    <td>
                        <button class="table-action"
                            data-edit="${expense.id}">Edit</button>
                        <button class="table-action delete"
                            data-delete="${expense.id}">Delete</button>
                    </td>` : ""}
            </tr>
        `).join("");
    }

    function renderCategorySummary(totals) {
        const container = document.getElementById("category-summary-list");
        const entries = Object.entries(totals || {})
            .sort((a, b) => b[1] - a[1]);

        if (!entries.length) {
            container.innerHTML = "<p>No expense data available.</p>";
            return;
        }

        container.innerHTML = entries.map(([category, amount]) => `
            <div class="category-row">
                <span>${escapeHTML(category)}</span>
                <strong>${currency(amount)}</strong>
            </div>
        `).join("");

        document.getElementById("highest-category").textContent =
            entries[0][0];
    }

    async function loadExpenses() {
        try {
            const data = await apiRequest(`${apiUrl}?${getFilters()}`);

            renderExpenses(data.expenses);

            document.getElementById("total-expenses").textContent =
                currency(data.summary.total_expenses);

            document.getElementById("expense-count").textContent =
                data.summary.expense_count;

            if (!Object.keys(data.summary.category_totals || {}).length) {
                document.getElementById("highest-category").textContent = "—";
            }

            renderCategorySummary(data.summary.category_totals);

            window.expenseRecords = data.expenses;
        } catch (error) {
            showAlert(error.message, "error");
        }
    }

    function resetForm() {
        if (!form) return;

        form.reset();
        document.getElementById("expense-id").value = "";
        document.getElementById("form-heading").textContent = "Add New Expense";
        document.getElementById("save-expense").textContent = "Save Expense";
        document.getElementById("cancel-edit").hidden = true;
    }

    if (form) {
        form.addEventListener("submit", async event => {
            event.preventDefault();

            const id = document.getElementById("expense-id").value;

            const payload = {
                title: document.getElementById("expense-title").value,
                category: document.getElementById("expense-category").value,
                amount: document.getElementById("expense-amount").value,
                expense_date: document.getElementById("expense-date").value,
                payment_method: document.getElementById("payment-method").value,
                vendor: document.getElementById("expense-vendor").value,
                reference_number: document.getElementById("reference-number").value,
                description: document.getElementById("expense-description").value
            };

            try {
                const data = await apiRequest(
                    id ? `${apiUrl}/${id}` : apiUrl,
                    {
                        method: id ? "PUT" : "POST",
                        body: JSON.stringify(payload)
                    }
                );

                showAlert(data.message);
                resetForm();
                await loadExpenses();
            } catch (error) {
                showAlert(error.message, "error");
            }
        });

        document.getElementById("cancel-edit").addEventListener(
            "click",
            resetForm
        );
    }

    tableBody.addEventListener("click", async event => {
        const editId = event.target.dataset.edit;
        const deleteId = event.target.dataset.delete;

        if (editId) {
            const expense = (window.expenseRecords || []).find(
                item => String(item.id) === String(editId)
            );

            if (!expense || !form) return;

            document.getElementById("expense-id").value = expense.id;
            document.getElementById("expense-title").value = expense.title;
            document.getElementById("expense-category").value = expense.category;
            document.getElementById("expense-amount").value = expense.amount;
            document.getElementById("expense-date").value = expense.expense_date;
            document.getElementById("payment-method").value = expense.payment_method;
            document.getElementById("expense-vendor").value = expense.vendor;
            document.getElementById("reference-number").value = expense.reference_number;
            document.getElementById("expense-description").value = expense.description;

            document.getElementById("form-heading").textContent = "Edit Expense";
            document.getElementById("save-expense").textContent = "Update Expense";
            document.getElementById("cancel-edit").hidden = false;

            form.scrollIntoView({ behavior: "smooth" });
        }

        if (deleteId) {
            if (!window.confirm("Are you sure you want to delete this expense?")) {
                return;
            }

            try {
                const data = await apiRequest(`${apiUrl}/${deleteId}`, {
                    method: "DELETE"
                });

                showAlert(data.message);
                await loadExpenses();
            } catch (error) {
                showAlert(error.message, "error");
            }
        }
    });

    ["expense-search", "filter-category", "filter-start-date", "filter-end-date"]
        .forEach(id => {
            document.getElementById(id).addEventListener(
                id === "expense-search" ? "input" : "change",
                loadExpenses
            );
        });

    document.getElementById("clear-filters").addEventListener("click", () => {
        document.getElementById("expense-search").value = "";
        document.getElementById("filter-category").value = "";
        document.getElementById("filter-start-date").value = "";
        document.getElementById("filter-end-date").value = "";
        loadExpenses();
    });

    loadExpenses();
});