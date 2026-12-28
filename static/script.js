
document.addEventListener("DOMContentLoaded", function () {

    const timerDisplay = document.getElementById("timer-display");
    const timerMode = document.getElementById("timer-mode");
    const timerDescription = document.getElementById("timer-description");
    const focusDuration = document.getElementById("focus-duration");
    const sessionCount = document.getElementById("session-count");

    // Pastikan elemen timer tersedia
    if (!timerDisplay || !focusDuration) {
        return;
    }

    let selectedDuration = parseInt(focusDuration.value) * 60;
    let remainingTime = selectedDuration;
    let timerInterval = null;
    let isBreakTime = false;
    let completedSessions = 0;

    // Menampilkan waktu dalam format menit:detik
    function updateDisplay() {
        const minutes = Math.floor(remainingTime / 60);
        const seconds = remainingTime % 60;

        timerDisplay.textContent =
            String(minutes).padStart(2, "0") + ":" +
            String(seconds).padStart(2, "0");
    }

    // Memulai timer
    function startTimer() {
        if (timerInterval !== null) {
            return;
        }

        timerInterval = setInterval(function () {
            if (remainingTime > 0) {
                remainingTime--;
                updateDisplay();
            } else {
                finishTimer();
            }
        }, 1000);
    }

    // Menghentikan sementara timer
    function pauseTimer() {
        clearInterval(timerInterval);
        timerInterval = null;
    }

    // Mengatur ulang timer
    function resetTimer() {
        pauseTimer();

        isBreakTime = false;
        selectedDuration = parseInt(focusDuration.value) * 60;
        remainingTime = selectedDuration;

        timerMode.textContent = "Focus Time";
        timerDescription.textContent =
            "Saatnya fokus mengerjakan tugas!";

        updateDisplay();
    }

    // Ketika waktu selesai
    function finishTimer() {
        pauseTimer();

        if (!isBreakTime) {
            completedSessions++;
            sessionCount.textContent = completedSessions;

            isBreakTime = true;
            remainingTime = 5 * 60;

            timerMode.textContent = "Break Time";
            timerDescription.textContent =
                "Waktunya istirahat sejenak!";

            updateDisplay();

            // Istirahat dimulai otomatis
            startTimer();

        } else {
            isBreakTime = false;
            selectedDuration = parseInt(focusDuration.value) * 60;
            remainingTime = selectedDuration;

            timerMode.textContent = "Focus Time";
            timerDescription.textContent =
                "Istirahat selesai. Siap untuk sesi belajar berikutnya?";

            updateDisplay();
        }
    }

    // Mengubah durasi belajar
    focusDuration.addEventListener("change", function () {
        if (!isBreakTime) {
            pauseTimer();

            selectedDuration = parseInt(focusDuration.value) * 60;
            remainingTime = selectedDuration;

            updateDisplay();
        }
    });

    // Menghubungkan tombol dengan fungsi
    document.getElementById("start-button").addEventListener(
        "click", startTimer
    );

    document.getElementById("pause-button").addEventListener(
        "click", pauseTimer
    );

    document.getElementById("reset-button").addEventListener(
        "click", resetTimer
    );

    updateDisplay();

});
