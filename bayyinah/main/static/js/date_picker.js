document.querySelectorAll(".date-field").forEach((field) => {
    const input = field.querySelector(".input-group input");
    const picker = field.querySelector(".date-picker");
    const button = field.querySelector(".date-picker-button");

    if (!("showPicker" in picker)) {
        button.hidden = true;
        return;
    }

    button.addEventListener("click", () => {
        picker.value = /^\d{4}-\d{2}-\d{2}$/.test(input.value) ? input.value : "";
        picker.showPicker();
    });

    picker.addEventListener("change", () => {
        input.value = picker.value;
    });
});
