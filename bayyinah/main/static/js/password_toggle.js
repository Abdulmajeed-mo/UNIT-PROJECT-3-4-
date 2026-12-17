document.querySelectorAll(".password-toggle").forEach((button) => {
    const input = button.parentElement.querySelector("input");
    const icon = button.querySelector("i");

    button.addEventListener("click", () => {
        const showing = input.type === "password";
        input.type = showing ? "text" : "password";
        icon.className = showing ? "bi bi-eye-slash" : "bi bi-eye";
        button.setAttribute("aria-pressed", String(showing));
    });
});
