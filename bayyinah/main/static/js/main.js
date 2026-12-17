document.querySelectorAll('.app-toast').forEach(toast => {
    const progress = toast.querySelector('.app-toast-progress');
    let remaining = 5000;

    const timer = setInterval(() => {
        remaining -= 100;
        progress.style.width = `${remaining / 5000 * 100}%`;

        if (remaining <= 0) {
            clearInterval(timer);
            bootstrap.Alert.getOrCreateInstance(toast).close();
        }
    }, 100);

    toast.addEventListener('close.bs.alert', () => {
        clearInterval(timer);
    });
});

const otpModalElement = document.getElementById('otpSentModal');

if (otpModalElement) {
    const otpModal = new bootstrap.Modal(otpModalElement);
    otpModal.show();
}

const otpInput = document.getElementById('otp-code');

if (otpInput) {
    otpInput.addEventListener('input', () => {
        otpInput.value = otpInput.value
            .replace(/[^0-9]/g, '')
            .slice(0, 6);
    });
}