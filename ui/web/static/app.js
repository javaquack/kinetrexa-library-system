// Premium Library Management System - Frontend Logic
const API_URL = ""; // Relative paths since hosted on same port

// State
let state = {
    token: localStorage.getItem("lib_token") || null,
    user: null,
    books: [],
    loans: [],
    unpaidFines: [],
    stats: null,
    adminHistory: [],
    adminFines: []
};

// Elements
const el = {
    loading: document.getElementById("loading-screen"),
    authView: document.getElementById("auth-view"),
    dashboardView: document.getElementById("dashboard-view"),
    
    // Auth Forms
    loginForm: document.getElementById("login-form"),
    registerForm: document.getElementById("register-form"),
    toggleAuthLink: document.getElementById("toggle-auth-link"),
    authSub: document.getElementById("auth-subtitle"),
    authTitle: document.getElementById("auth-title"),
    authSubmitBtnText: document.getElementById("auth-submit-btn-text"),
    
    // Nav elements
    navLinks: document.getElementById("nav-links"),
    userProfileBadge: document.getElementById("user-profile-badge"),
    userName: document.getElementById("user-name"),
    userRole: document.getElementById("user-role"),
    userStatus: document.getElementById("user-status"),
    btnLogout: document.getElementById("btn-logout"),
    
    // Views
    catalogView: document.getElementById("catalog-view"),
    borrowsView: document.getElementById("borrows-view"),
    adminView: document.getElementById("admin-view"),
    
    // Catalog
    searchInput: document.getElementById("search-input"),
    btnSearch: document.getElementById("btn-search"),
    booksGrid: document.getElementById("books-grid"),
    btnAddBook: document.getElementById("btn-add-book"),
    
    // Modals
    bookModal: document.getElementById("book-modal"),
    bookForm: document.getElementById("book-form"),
    modalTitle: document.getElementById("modal-title"),
    bookIdInput: document.getElementById("book-id"),
    
    // Dashboard widgets
    widgetTotalBooks: document.getElementById("w-total-books"),
    widgetAvailableBooks: document.getElementById("w-available-books"),
    widgetActiveBorrows: document.getElementById("w-active-borrows"),
    widgetOverdueLoans: document.getElementById("w-overdue-loans"),
    widgetTotalFines: document.getElementById("w-total-fines"),
    widgetTotalFinesContainer: document.getElementById("w-fines-container"),
    
    // Lists
    borrowsTableBody: document.getElementById("borrows-table-body"),
    adminHistoryTableBody: document.getElementById("admin-history-table-body"),
    adminFinesTableBody: document.getElementById("admin-fines-table-body"),
    btnTriggerOverdue: document.getElementById("btn-trigger-overdue"),
    
    // Toast
    toastContainer: document.getElementById("toast-container")
};

// Mode (login vs register)
let authMode = "login";

// Initializer
async function init() {
    setupEventListeners();
    
    if (state.token) {
        try {
            await fetchUserProfile();
            showDashboard();
        } catch (err) {
            console.error("Auth token invalid", err);
            logout();
        }
    } else {
        showAuth();
    }
    
    setTimeout(() => {
        el.loading.style.opacity = "0";
        setTimeout(() => el.loading.style.display = "none", 500);
    }, 300);
}

// Event Listeners
function setupEventListeners() {
    // Auth Toggle
    el.toggleAuthLink.addEventListener("click", (e) => {
        e.preventDefault();
        toggleAuthMode();
    });
    
    // Form Submissions
    el.loginForm.addEventListener("submit", handleAuthSubmit);
    
    // Logout
    el.btnLogout.addEventListener("click", logout);
    
    // Navigation
    document.querySelectorAll("[data-view]").forEach(link => {
        link.addEventListener("click", (e) => {
            e.preventDefault();
            const view = e.currentTarget.getAttribute("data-view");
            switchView(view);
        });
    });
    
    // Catalog Search
    el.btnSearch.addEventListener("click", () => fetchBooks(el.searchInput.value));
    el.searchInput.addEventListener("keypress", (e) => {
        if (e.key === "Enter") fetchBooks(el.searchInput.value);
    });
    
    // Add Book Modal Open
    if (el.btnAddBook) {
        el.btnAddBook.addEventListener("click", () => openBookModal());
    }
    
    // Modal Close
    document.querySelectorAll(".modal-close").forEach(btn => {
        btn.addEventListener("click", closeBookModal);
    });
    
    // Book Form Submit
    el.bookForm.addEventListener("submit", handleBookSubmit);
    
    // Overdue Job Trigger
    if (el.btnTriggerOverdue) {
        el.btnTriggerOverdue.addEventListener("click", triggerOverdueCheck);
    }
}

// Global Toast System
function showToast(message, type = "info") {
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    
    let icon = "fa-info-circle";
    if (type === "success") icon = "fa-check-circle";
    if (type === "error") icon = "fa-exclamation-circle";
    if (type === "warning") icon = "fa-exclamation-triangle";
    
    toast.innerHTML = `
        <i class="fas ${icon}"></i>
        <span>${message}</span>
    `;
    
    el.toastContainer.appendChild(toast);
    
    setTimeout(() => {
        toast.style.opacity = "0";
        toast.style.transform = "translateX(50px)";
        setTimeout(() => toast.remove(), 400);
    }, 4000);
}

// Fetch helper with auth header injection
async function apiCall(endpoint, options = {}) {
    options.headers = options.headers || {};
    if (state.token) {
        options.headers["Authorization"] = `Bearer ${state.token}`;
    }
    if (options.body && !(options.body instanceof FormData)) {
        options.headers["Content-Type"] = "application/json";
    }
    
    // Resolve absolute URL if API_URL config is set
    const url = (typeof LMS_CONFIG !== "undefined" && LMS_CONFIG.API_URL) 
        ? `${LMS_CONFIG.API_URL}${endpoint}` 
        : endpoint;
        
    const response = await fetch(url, options);
    
    if (response.status === 204) return null;
    
    let data;
    const contentType = response.headers.get("content-type");
    if (contentType && contentType.includes("application/json")) {
        data = await response.json();
    } else {
        const errorText = await response.text();
        throw new Error(errorText || `Request failed with status ${response.status}`);
    }
    
    if (!response.ok) {
        throw new Error(data.detail || "Request failed");
    }
    return data;
}

// Fetch User Profile
async function fetchUserProfile() {
    const user = await apiCall("/api/auth/me");
    state.user = user;
    renderUserBadge();
}

function renderUserBadge() {
    el.userName.textContent = state.user.name;
    el.userRole.textContent = state.user.role;
    el.userRole.className = `role-badge ${state.user.role === "Librarian" ? "role-librarian" : "role-member"}`;
    
    el.userStatus.textContent = state.user.status;
    el.userStatus.className = `status-badge ${state.user.status === "Active" ? "status-active" : "status-suspended"}`;
    
    // Toggle Librarian specific elements
    const librarianElements = document.querySelectorAll(".librarian-only");
    librarianElements.forEach(item => {
        if (state.user.role === "Librarian") {
            item.style.display = "";
        } else {
            item.style.display = "none";
        }
    });
}

// Auth toggle view
function toggleAuthMode() {
    if (authMode === "login") {
        authMode = "register";
        el.authTitle.textContent = "Create Account";
        el.authSub.textContent = "Sign up to join our library system";
        document.getElementById("register-fields").style.display = "block";
        document.getElementById("reg-name").setAttribute("required", "required");
        el.authSubmitBtnText.textContent = "Sign Up";
        el.toggleAuthLink.textContent = "Login here";
        document.getElementById("toggle-auth-prefix").textContent = "Already have an account? ";
    } else {
        authMode = "login";
        el.authTitle.textContent = "Welcome Back";
        el.authSub.textContent = "Sign in to manage your library books";
        document.getElementById("register-fields").style.display = "none";
        document.getElementById("reg-name").removeAttribute("required");
        el.authSubmitBtnText.textContent = "Sign In";
        el.toggleAuthLink.textContent = "Sign up here";
        document.getElementById("toggle-auth-prefix").textContent = "Don't have an account? ";
    }
}

// Auth submit handler
async function handleAuthSubmit(e) {
    e.preventDefault();
    const email = document.getElementById("auth-email").value;
    const password = document.getElementById("auth-password").value;
    
    try {
        if (authMode === "login") {
            const data = await apiCall("/api/auth/login", {
                method: "POST",
                body: JSON.stringify({ email, password })
            });
            state.token = data.access_token;
            state.user = data.user;
            localStorage.setItem("lib_token", state.token);
            
            showToast("Successfully logged in!", "success");
            renderUserBadge();
            showDashboard();
        } else {
            const name = document.getElementById("reg-name").value;
            await apiCall("/api/auth/register", {
                method: "POST",
                body: JSON.stringify({ name, email, password })
            });
            showToast("Registration successful! You can now log in.", "success");
            toggleAuthMode();
            document.getElementById("reg-name").value = "";
            document.getElementById("auth-password").value = "";
        }
    } catch (err) {
        showToast(err.message, "error");
    }
}

function logout() {
    state.token = null;
    state.user = null;
    localStorage.removeItem("lib_token");
    showAuth();
    showToast("Logged out successfully.", "info");
}

// Navigation Views switcher
function showAuth() {
    el.authView.style.display = "flex";
    el.dashboardView.style.display = "none";
}

function showDashboard() {
    el.authView.style.display = "none";
    el.dashboardView.style.display = "flex";
    
    // Default route
    switchView("catalog");
}

function switchView(viewName) {
    // Nav bar active classes
    document.querySelectorAll("[data-view]").forEach(link => {
        if (link.getAttribute("data-view") === viewName) {
            link.classList.add("active");
        } else {
            link.classList.remove("active");
        }
    });
    
    // View element visibility
    document.querySelectorAll(".view-section").forEach(section => {
        section.classList.remove("active");
    });
    
    if (viewName === "catalog") {
        el.catalogView.classList.add("active");
        fetchBooks();
    } else if (viewName === "borrows") {
        el.borrowsView.classList.add("active");
        fetchMyLoans();
    } else if (viewName === "admin") {
        if (state.user.role !== "Librarian") {
            showToast("Access Denied: Librarian role required.", "error");
            switchView("catalog");
            return;
        }
        el.adminView.classList.add("active");
        fetchAdminDashboard();
    }
}

// Catalog View: Fetch and Render Books
async function fetchBooks(query = "") {
    try {
        const books = await apiCall(`/api/books?q=${encodeURIComponent(query)}`);
        state.books = books;
        renderBooks();
    } catch (err) {
        showToast(err.message, "error");
    }
}

function renderBooks() {
    el.booksGrid.innerHTML = "";
    
    if (state.books.length === 0) {
        el.booksGrid.innerHTML = `
            <div class="empty-state" style="grid-column: 1 / -1;">
                <i class="fas fa-book-open"></i>
                <h4>No books found</h4>
                <p>Try searching for a different title, author, or genre.</p>
            </div>
        `;
        return;
    }
    
    state.books.forEach(book => {
        const isLibrarian = state.user && state.user.role === "Librarian";
        const available = book.available_copies;
        const total = book.total_copies;
        const fillPercentage = total > 0 ? (available / total) * 100 : 0;
        
        let trackClass = "";
        if (available === 0) trackClass = "empty";
        else if (available <= total * 0.3) trackClass = "low";
        
        const card = document.createElement("div");
        card.className = "book-card";
        card.innerHTML = `
            ${book.genre ? `<span class="book-genre-badge">${book.genre}</span>` : `<span class="book-genre-badge" style="opacity:0.3">General</span>`}
            <h3 class="book-title" title="${book.title}">${book.title}</h3>
            <p class="book-author">by ${book.author}</p>
            
            <div class="book-details">
                <div class="detail-row">
                    <span>ISBN:</span>
                    <span>${book.isbn}</span>
                </div>
                ${book.publisher ? `
                <div class="detail-row">
                    <span>Publisher:</span>
                    <span>${book.publisher} (${book.year || 'N/A'})</span>
                </div>` : ''}
                ${book.shelf_location ? `
                <div class="detail-row">
                    <span>Location:</span>
                    <span>${book.shelf_location}</span>
                </div>` : ''}
            </div>
            
            <div class="book-availability-bar">
                <div class="stock-label">
                    <span>Availability</span>
                    <span>${available} / ${total} copies</span>
                </div>
                <div class="stock-track">
                    <div class="stock-fill ${trackClass}" style="width: ${fillPercentage}%"></div>
                </div>
            </div>
            
            <div class="book-actions">
                ${isLibrarian ? `
                    <button class="btn-primary" onclick="openBookModal(${book.id})"><i class="fas fa-edit"></i> Edit</button>
                    <button class="btn-icon-only delete-btn" onclick="deleteBook(${book.id})" title="Delete Book"><i class="fas fa-trash-alt"></i></button>
                ` : `
                    <button class="btn-primary" ${available === 0 || state.user.status === 'Suspended' ? 'disabled' : ''} onclick="borrowBook(${book.id})">
                        <i class="fas fa-bookmark"></i> Borrow
                    </button>
                `}
            </div>
        `;
        el.booksGrid.appendChild(card);
    });
}

// Book operations
async function borrowBook(bookId) {
    try {
        await apiCall(`/api/transactions/borrow/${bookId}`, { method: "POST" });
        showToast("Book borrowed successfully!", "success");
        // Reload details
        fetchBooks(el.searchInput.value);
        // Refresh User state in case of suspend locks (e.g. they had active fine limits, though borrow endpoint checks fines)
        await fetchUserProfile();
    } catch (err) {
        showToast(err.message, "error");
    }
}

async function deleteBook(bookId) {
    if (!confirm("Are you sure you want to delete this book? This action cannot be undone.")) return;
    try {
        await apiCall(`/api/books/${bookId}`, { method: "DELETE" });
        showToast("Book deleted successfully.", "success");
        fetchBooks(el.searchInput.value);
    } catch (err) {
        showToast(err.message, "error");
    }
}

// Modals logic
function openBookModal(bookId = null) {
    el.bookForm.reset();
    el.bookIdInput.value = "";
    
    if (bookId) {
        el.modalTitle.textContent = "Edit Book Information";
        const book = state.books.find(b => b.id === bookId);
        if (book) {
            el.bookIdInput.value = book.id;
            document.getElementById("book-isbn").value = book.isbn;
            document.getElementById("book-isbn").disabled = true; // Block ISBN updates
            document.getElementById("book-title").value = book.title;
            document.getElementById("book-author").value = book.author;
            document.getElementById("book-publisher").value = book.publisher || "";
            document.getElementById("book-year").value = book.year || "";
            document.getElementById("book-genre").value = book.genre || "";
            document.getElementById("book-copies").value = book.total_copies;
            document.getElementById("book-shelf").value = book.shelf_location || "";
        }
    } else {
        el.modalTitle.textContent = "Register New Book";
        document.getElementById("book-isbn").disabled = false;
    }
    
    el.bookModal.classList.add("active");
}

function closeBookModal() {
    el.bookModal.classList.remove("active");
}

async function handleBookSubmit(e) {
    e.preventDefault();
    const bookId = el.bookIdInput.value;
    
    const payload = {
        title: document.getElementById("book-title").value,
        author: document.getElementById("book-author").value,
        publisher: document.getElementById("book-publisher").value || null,
        year: parseInt(document.getElementById("book-year").value) || null,
        genre: document.getElementById("book-genre").value || null,
        total_copies: parseInt(document.getElementById("book-copies").value),
        shelf_location: document.getElementById("book-shelf").value || null
    };
    
    if (!bookId) {
        payload.isbn = document.getElementById("book-isbn").value;
    }
    
    try {
        if (bookId) {
            // Edit Book
            await apiCall(`/api/books/${bookId}`, {
                method: "PUT",
                body: JSON.stringify(payload)
            });
            showToast("Book updated successfully!", "success");
        } else {
            // Create Book
            await apiCall("/api/books", {
                method: "POST",
                body: JSON.stringify(payload)
            });
            showToast("Book registered successfully!", "success");
        }
        closeBookModal();
        fetchBooks(el.searchInput.value);
    } catch (err) {
        showToast(err.message, "error");
    }
}

// User Borrows View
async function fetchMyLoans() {
    try {
        const history = await apiCall("/api/transactions/history");
        state.loans = history;
        
        const unpaid = await apiCall("/api/transactions/unpaid-fines");
        state.unpaidFines = unpaid;
        
        renderMyLoans();
    } catch (err) {
        showToast(err.message, "error");
    }
}

function renderMyLoans() {
    el.borrowsTableBody.innerHTML = "";
    
    if (state.loans.length === 0) {
        el.borrowsTableBody.innerHTML = `
            <tr>
                <td colspan="6" class="empty-state">
                    <i class="fas fa-history"></i>
                    <h4>No borrowing history</h4>
                    <p>When you borrow books, your record will appear here.</p>
                </td>
            </tr>
        `;
        return;
    }
    
    state.loans.forEach(loan => {
        const tr = document.createElement("tr");
        
        let statusClass = "badge-borrowed";
        if (loan.status === "Returned") statusClass = "badge-returned";
        if (loan.status === "Overdue") statusClass = "badge-overdue";
        
        const bDate = new Date(loan.borrow_date).toLocaleDateString();
        const dDate = new Date(loan.due_date).toLocaleDateString();
        const rDate = loan.return_date ? new Date(loan.return_date).toLocaleDateString() : "-";
        
        // Check if there is an associated fine
        let fineAction = "-";
        if (loan.fine) {
            const isPaid = loan.fine.paid_status === "Paid";
            fineAction = `
                <div style="display:flex; flex-direction:column; gap:4px">
                    <span class="badge ${isPaid ? 'badge-paid' : 'badge-unpaid'}">
                        $${loan.fine.amount.toFixed(2)} (${loan.fine.paid_status})
                    </span>
                    ${!isPaid ? `<button class="btn-secondary" style="padding:4px 8px; font-size:0.8rem; border-radius:6px" onclick="payFine(${loan.fine.id})"><i class="fas fa-credit-card"></i> Pay</button>` : ''}
                </div>
            `;
        }
        
        const isActive = loan.status === "Borrowed" || loan.status === "Overdue";
        const returnAction = isActive ? `
            <button class="btn-primary" style="padding: 6px 12px; font-size:0.85rem;" onclick="returnBook(${loan.book_id})">
                <i class="fas fa-reply"></i> Return
            </button>
        ` : `<span style="color:var(--text-muted)">Completed</span>`;
        
        tr.innerHTML = `
            <td>
                <div style="font-weight:600">${loan.book_title}</div>
                <div style="font-size:0.8rem; color:var(--text-muted)">ISBN: ${loan.book_isbn}</div>
            </td>
            <td>${bDate}</td>
            <td>${dDate}</td>
            <td>${rDate}</td>
            <td><span class="badge ${statusClass}">${loan.status}</span></td>
            <td>${fineAction}</td>
            <td>${returnAction}</td>
        `;
        el.borrowsTableBody.appendChild(tr);
    });
}

async function returnBook(bookId) {
    try {
        await apiCall(`/api/transactions/return/${bookId}`, { method: "POST" });
        showToast("Book returned successfully!", "success");
        fetchMyLoans();
        await fetchUserProfile(); // Refresh fine suspension status
    } catch (err) {
        showToast(err.message, "error");
    }
}

async function payFine(fineId) {
    try {
        await apiCall(`/api/transactions/fines/pay/${fineId}`, { method: "POST" });
        showToast("Fine paid successfully! Status updated.", "success");
        fetchMyLoans();
        await fetchUserProfile(); // Restore status
    } catch (err) {
        showToast(err.message, "error");
    }
}

// Admin / Librarian Panel View
async function fetchAdminDashboard() {
    try {
        // Load widgets
        const stats = await apiCall("/api/transactions/dashboard-stats");
        state.stats = stats;
        renderAdminWidgets();
        
        // Load logs
        const history = await apiCall("/api/transactions/all-history");
        state.adminHistory = history;
        renderAdminHistory();
        
        // Load fines
        const fines = await apiCall("/api/transactions/all-fines");
        state.adminFines = fines;
        renderAdminFines();
    } catch (err) {
        showToast(err.message, "error");
    }
}

function renderAdminWidgets() {
    el.widgetTotalBooks.textContent = state.stats.total_books;
    el.widgetAvailableBooks.textContent = `${state.stats.available_books} / ${state.stats.total_books}`;
    el.widgetActiveBorrows.textContent = state.stats.active_borrows;
    el.widgetOverdueLoans.textContent = state.stats.overdue_loans;
    
    // Fines Widget
    if (state.stats.total_unpaid_fines > 0) {
        el.widgetTotalFinesContainer.style.background = "var(--danger-grad)";
        el.widgetTotalFinesContainer.style.color = "white";
        el.widgetTotalFines.textContent = `$${state.stats.total_unpaid_fines.toFixed(2)}`;
    } else {
        el.widgetTotalFinesContainer.style.background = "";
        el.widgetTotalFinesContainer.style.color = "";
        el.widgetTotalFines.textContent = "$0.00";
    }
}

function renderAdminHistory() {
    el.adminHistoryTableBody.innerHTML = "";
    
    if (state.adminHistory.length === 0) {
        el.adminHistoryTableBody.innerHTML = `
            <tr>
                <td colspan="6" class="empty-state">
                    <i class="fas fa-list"></i>
                    <h4>No transactional logs found</h4>
                </td>
            </tr>
        `;
        return;
    }
    
    state.adminHistory.forEach(loan => {
        const tr = document.createElement("tr");
        let statusClass = "badge-borrowed";
        if (loan.status === "Returned") statusClass = "badge-returned";
        if (loan.status === "Overdue") statusClass = "badge-overdue";
        
        const bDate = new Date(loan.borrow_date).toLocaleDateString();
        const dDate = new Date(loan.due_date).toLocaleDateString();
        const rDate = loan.return_date ? new Date(loan.return_date).toLocaleDateString() : "-";
        
        tr.innerHTML = `
            <td>
                <div style="font-weight:600">${loan.book_title}</div>
                <div style="font-size:0.8rem; color:var(--text-muted)">ISBN: ${loan.book_isbn}</div>
            </td>
            <td>
                <div style="font-weight:500">${loan.user_email}</div>
            </td>
            <td>${bDate}</td>
            <td>${dDate}</td>
            <td>${rDate}</td>
            <td><span class="badge ${statusClass}">${loan.status}</span></td>
        `;
        el.adminHistoryTableBody.appendChild(tr);
    });
}

function renderAdminFines() {
    el.adminFinesTableBody.innerHTML = "";
    
    if (state.adminFines.length === 0) {
        el.adminFinesTableBody.innerHTML = `
            <tr>
                <td colspan="5" class="empty-state">
                    <i class="fas fa-receipt"></i>
                    <h4>No active fine records</h4>
                    <p>Great! All fines have been paid or waived.</p>
                </td>
            </tr>
        `;
        return;
    }
    
    state.adminFines.forEach(fine => {
        const tr = document.createElement("tr");
        const date = new Date(fine.created_date).toLocaleDateString();
        
        const isPaid = fine.paid_status === "Paid";
        const action = !isPaid ? `
            <button class="btn-primary" style="padding: 4px 8px; font-size:0.8rem; border-radius:6px" onclick="adminPayFine(${fine.id})">
                <i class="fas fa-cash-register"></i> Collect payment
            </button>
        ` : `<span style="color:var(--text-muted)">Paid</span>`;
        
        tr.innerHTML = `
            <td>${fine.user_email}</td>
            <td>${fine.book_title}</td>
            <td>$${fine.amount.toFixed(2)}</td>
            <td><span class="badge ${isPaid ? 'badge-paid' : 'badge-unpaid'}">${fine.paid_status}</span></td>
            <td>${action}</td>
        `;
        el.adminFinesTableBody.appendChild(tr);
    });
}

async function adminPayFine(fineId) {
    try {
        await apiCall(`/api/transactions/fines/pay/${fineId}`, { method: "POST" });
        showToast("Collected fine payment successfully.", "success");
        fetchAdminDashboard();
    } catch (err) {
        showToast(err.message, "error");
    }
}

// Trigger overdue scheduler job manually
async function triggerOverdueCheck() {
    const icon = el.btnTriggerOverdue.querySelector("i");
    icon.classList.add("fa-spin");
    el.btnTriggerOverdue.disabled = true;
    
    try {
        const result = await apiCall("/api/transactions/overdue/trigger", { method: "POST" });
        showToast(`Overdue check done! Updated ${result.updated_records} records.`, "success");
        fetchAdminDashboard();
    } catch (err) {
        showToast(err.message, "error");
    } finally {
        icon.classList.remove("fa-spin");
        el.btnTriggerOverdue.disabled = false;
    }
}

// Run
window.addEventListener("DOMContentLoaded", init);
