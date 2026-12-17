const cropPanel = document.querySelector(".photo-crop");

if (cropPanel && window.Cropper) {
    const form = cropPanel.closest("form");
    const input = form.querySelector('input[type="file"]');
    const image = cropPanel.querySelector(".photo-crop-image");
    let cropper = null;
    let cropped = false;

    input.addEventListener("change", () => {
        const file = input.files[0];

        if (cropper) {
            cropper.destroy();
            cropper = null;
        }

        if (!file || !file.type.startsWith("image/")) {
            cropPanel.hidden = true;
            return;
        }

        cropPanel.hidden = false;
        image.src = URL.createObjectURL(file);
        cropper = new Cropper(image, {
            aspectRatio: 1,
            viewMode: 3,
            dragMode: "move",
            autoCropArea: 0.85,
            cropBoxMovable: false,
            cropBoxResizable: false,
            toggleDragModeOnDblclick: false,
            background: false,
            preview: cropPanel.querySelector(".photo-crop-preview"),
        });
    });

    cropPanel.querySelectorAll("[data-zoom]").forEach((button) => {
        button.addEventListener("click", () => {
            if (cropper) {
                cropper.zoom(Number(button.dataset.zoom));
            }
        });
    });

    form.addEventListener("submit", (event) => {
        if (!cropper || cropped) {
            return;
        }

        event.preventDefault();
        const size = Math.min(512, Math.round(cropper.getData().width));
        const canvas = cropper.getCroppedCanvas({
            width: size,
            height: size,
            fillColor: "#fff",
            imageSmoothingQuality: "high",
        });

        canvas.toBlob((blob) => {
            const files = new DataTransfer();
            files.items.add(new File([blob], "photo.jpg", { type: "image/jpeg" }));
            input.files = files.files;
            cropped = true;
            form.requestSubmit(event.submitter);
        }, "image/jpeg", 0.9);
    });
}
