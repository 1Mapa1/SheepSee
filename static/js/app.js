(function () {
    "use strict";

    const form = document.getElementById("upload-form");
    const photoInput = document.getElementById("photo");
    const fileNameEl = document.getElementById("file-name");
    const submitBtn = document.getElementById("submit-btn");
    const statusEl = document.getElementById("status");
    const resultSection = document.getElementById("result-section");
    const resultFilename = document.getElementById("result-filename");
    const resultCount = document.getElementById("result-count");
    const resultTime = document.getElementById("result-time");
    const resultImage = document.getElementById("result-image");
    const historyLoading = document.getElementById("history-loading");
    const historyEmpty = document.getElementById("history-empty");
    const historyTable = document.getElementById("history-table");
    const historyBody = document.getElementById("history-body");

    const MAX_SIZE = 10 * 1024 * 1024;
    const ALLOWED_EXT = ["jpg", "jpeg", "jfif", "png", "webp"];

    photoInput.addEventListener("change", function () {
        if (photoInput.files && photoInput.files.length > 0) {
            fileNameEl.textContent = photoInput.files[0].name;
        } else {
            fileNameEl.textContent = "Файл не выбран";
        }
        clearStatus();
    });

    form.addEventListener("submit", async function (e) {
        e.preventDefault();
        clearStatus();
        resultSection.classList.add("hidden");

        if (!photoInput.files || photoInput.files.length === 0) {
            showError("Файл не выбран. Выберите фотографию пастбища.");
            return;
        }

        const file = photoInput.files[0];
        const ext = file.name.split(".").pop().toLowerCase();

        if (!ALLOWED_EXT.includes(ext)) {
            showError("Неподдерживаемый формат. Разрешены только JPG, JPEG, JFIF, PNG и WebP.");
            return;
        }

        if (file.size > MAX_SIZE) {
            showError("Файл слишком большой. Максимальный размер — 10 МБ.");
            return;
        }

        setProcessing(true);

        const formData = new FormData();
        formData.append("photo", file);

        try {
            const response = await fetch("/api/count", {
                method: "POST",
                body: formData,
            });

            let data;
            try {
                data = await response.json();
            } catch {
                showError("Не удалось прочитать ответ сервера.");
                return;
            }

            if (!response.ok || !data.success) {
                showError(data.error || "Произошла ошибка при обработке.");
                return;
            }

            showResult(data);
            loadHistory();
        } catch {
            showError("Не удалось связаться с сервером. Убедитесь, что приложение запущено.");
        } finally {
            setProcessing(false);
        }
    });

    function setProcessing(isProcessing) {
        submitBtn.disabled = isProcessing;
        if (isProcessing) {
            statusEl.textContent = "Идёт обработка...";
            statusEl.className = "status processing";
        } else if (!statusEl.classList.contains("error")) {
            statusEl.textContent = "";
            statusEl.className = "status";
        }
    }

    function showError(message) {
        statusEl.textContent = message;
        statusEl.className = "status error";
    }

    function clearStatus() {
        statusEl.textContent = "";
        statusEl.className = "status";
    }

    function showResult(data) {
        resultFilename.textContent = data.original_filename;
        resultCount.textContent = "Обнаружено овец: " + data.count;
        resultTime.textContent = data.processing_time_seconds;
        resultImage.src = data.result_url + "?t=" + Date.now();
        resultSection.classList.remove("hidden");
        statusEl.textContent = "Готово!";
        statusEl.className = "status success";
    }

    async function loadHistory() {
        historyLoading.classList.remove("hidden");
        historyEmpty.classList.add("hidden");
        historyTable.classList.add("hidden");
        historyEmpty.textContent = "История пуста. Загрузите первое фото.";

        try {
            const response = await fetch("/api/history");
            const data = await response.json();

            historyLoading.classList.add("hidden");

            if (!data.success || !data.history || data.history.length === 0) {
                historyEmpty.classList.remove("hidden");
                return;
            }

            historyBody.innerHTML = "";
            data.history.forEach(function (item) {
                const row = document.createElement("tr");
                row.innerHTML =
                    "<td>" + escapeHtml(item.processed_at) + "</td>" +
                    "<td>" + escapeHtml(item.original_filename) + "</td>" +
                    "<td>" + item.sheep_count + "</td>" +
                    "<td>" + item.processing_time_seconds + "</td>" +
                    '<td><a href="/static/results/' +
                    escapeHtml(item.result_filename) +
                    '" target="_blank" rel="noopener">Открыть</a></td>';
                historyBody.appendChild(row);
            });

            historyTable.classList.remove("hidden");
        } catch {
            historyLoading.classList.add("hidden");
            historyEmpty.textContent = "Не удалось загрузить историю.";
            historyEmpty.classList.remove("hidden");
        }
    }

    function escapeHtml(text) {
        const div = document.createElement("div");
        div.textContent = text;
        return div.innerHTML;
    }

    loadHistory();
})();
