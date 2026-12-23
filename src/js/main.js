document.addEventListener("DOMContentLoaded", function () {
    const API = "/api";

    function getToken() {
        return localStorage.getItem("quietspaceToken");
    }

    async function request(path, options) {
        options = options || {};
        options.headers = options.headers || {};
        options.headers["Content-Type"] = "application/json";
        if (getToken()) {
            options.headers.Authorization = "Bearer " + getToken();
        }
        const response = await fetch(API + path, options);
        const result = await response.json();
        if (!response.ok) {
            throw new Error(result.detail || "Something went wrong.");
        }
        return result;
    }

    function showError(error) {
        alert(error.message);
    }

    const signupForm = document.getElementById("signupForm");
    if (signupForm) {
        signupForm.addEventListener("submit", async function (event) {
            event.preventDefault();
            try {
                await request("/signup", {
                    method: "POST",
                    body: JSON.stringify({
                        name: document.getElementById("signupName").value,
                        username: document.getElementById("signupUsername").value,
                        password: document.getElementById("signupPassword").value
                    })
                });
                alert("Account created. Please log in.");
                window.location.href = "login.html";
            } catch (error) { showError(error); }
        });
    }

    const loginForm = document.getElementById("loginForm");
    if (loginForm) {
        loginForm.addEventListener("submit", async function (event) {
            event.preventDefault();
            try {
                const result = await request("/login", {
                    method: "POST",
                    body: JSON.stringify({
                        username: document.getElementById("loginUsername").value,
                        password: document.getElementById("loginPassword").value
                    })
                });
                localStorage.setItem("quietspaceToken", result.access_token);
                window.location.href = "../index.html";
            } catch (error) { showError(error); }
        });
    }

    async function showFeed() {
        const feed = document.getElementById("feed");
        if (!feed) return;
        try {
            const posts = await request("/posts");
            feed.textContent = "";
            if (posts.length === 0) {
                feed.textContent = "No posts yet. Be the first to share something!";
            }
            posts.forEach(function (post) {
                const article = document.createElement("article");
                article.className = "post";
                const heading = document.createElement("h4");
                heading.textContent = post.username;
                const paragraph = document.createElement("p");
                paragraph.textContent = post.content;
                const date = document.createElement("small");
                date.textContent = new Date(post.created_at).toLocaleString();
                article.append(heading, paragraph, date);
                feed.appendChild(article);
            });
        } catch (error) { feed.textContent = error.message; }
    }

    const postForm = document.getElementById("postForm");
    if (postForm) {
        postForm.addEventListener("submit", async function (event) {
            event.preventDefault();
            const content = document.getElementById("postContent").value.trim();
            try {
                await request("/posts", { method: "POST", body: JSON.stringify({ content: content }) });
                document.getElementById("postContent").value = "";
                showFeed();
            } catch (error) { showError(error); }
        });
    }

    async function showProfile() {
        const name = document.getElementById("profileName");
        const username = document.getElementById("profileUsername");
        const list = document.getElementById("profilePosts");
        if (!name || !username || !list) return;
        if (!getToken()) {
            name.textContent = "Guest User";
            username.textContent = "Log in to see your profile.";
            list.textContent = "Please log in first.";
            return;
        }
        try {
            const user = await request("/me");
            name.textContent = user.name;
            username.textContent = "@" + user.username;
            const posts = await request("/my-posts");
            list.textContent = "";
            if (posts.length === 0) list.textContent = "You have not posted anything yet.";
            posts.forEach(function (post) {
                const article = document.createElement("article");
                article.className = "post";
                const paragraph = document.createElement("p");
                paragraph.textContent = post.content;
                const date = document.createElement("small");
                date.textContent = new Date(post.created_at).toLocaleString();
                article.append(paragraph, date);
                list.appendChild(article);
            });
        } catch (error) { list.textContent = error.message; }
    }

    const settingsUsername = document.getElementById("settingsUsername");
    if (settingsUsername) {
        if (!getToken()) {
            settingsUsername.textContent = "You are browsing as a guest.";
        } else {
            request("/me").then(function (user) {
                settingsUsername.textContent = "Logged in as @" + user.username;
            }).catch(function (error) { settingsUsername.textContent = error.message; });
        }
    }

    const logoutButton = document.getElementById("logoutButton");
    if (logoutButton) {
        logoutButton.addEventListener("click", function () {
            localStorage.removeItem("quietspaceToken");
            window.location.href = "../index.html";
        });
    }

    const clearDataButton = document.getElementById("clearDataButton");
    if (clearDataButton) {
        clearDataButton.addEventListener("click", function () {
            if (confirm("Log out on this browser? Your account and posts in the database will stay.")) {
                localStorage.removeItem("quietspaceToken");
                window.location.href = "../index.html";
            }
        });
    }

    showFeed();
    showProfile();
});
