document.querySelectorAll(".vehicle-search").forEach((group) => {
    const sections = group.closest("form").querySelectorAll("[data-search]");

    const showChoice = () => {
        const choice = group.querySelector("input:checked").value;

        sections.forEach((section) => {
            const active = section.dataset.search === choice;
            section.hidden = !active;
            section.querySelectorAll("input").forEach((input) => {
                input.disabled = !active;
            });
        });
    };

    group.addEventListener("change", showChoice);
    showChoice();
});
