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