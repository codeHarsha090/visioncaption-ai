// VisionCaption AI - Upload JavaScript

document.addEventListener('DOMContentLoaded', function() {
    initUpload();
});

const STAGE_ORDER = ['loading', 'caption', 'objects', 'ocr', 'scene', 'analysis', 'saving', 'completed'];

function initUpload() {
    const dropZone = document.getElementById('drop-zone');
    const imageInput = document.getElementById('image-input');
    const cameraInput = document.getElementById('camera-input');
    const cameraBtn = document.getElementById('camera-btn');
    const galleryBtn = document.getElementById('gallery-btn');
    const clearPreview = document.getElementById('clear-preview');
    const submitBtn = document.getElementById('submit-btn');
    const uploadForm = document.getElementById('upload-form');
    const progressSection = document.getElementById('progress-section');
    const retryBtn = document.getElementById('retry-btn');

    if (!dropZone || !imageInput) return;

    if (galleryBtn) {
        galleryBtn.addEventListener('click', function() {
            imageInput.click();
        });
    }
    if (cameraBtn && cameraInput) {
        cameraBtn.addEventListener('click', function() {
            cameraInput.click();
        });
        cameraInput.addEventListener('change', function() {
            if (this.files && this.files.length > 0) {
                try {
                    const dt = new DataTransfer();
                    dt.items.add(this.files[0]);
                    imageInput.files = dt.files;
                } catch (err) {
                    console.warn('DataTransfer fallback:', err);
                }
                handleFiles(this.files);
            }
        });
    }

    // Resume polling if the server returned an in-progress status_url (e.g., from Retry/POST)
    if (uploadForm && uploadForm.dataset.statusUrl) {
        if (progressSection) progressSection.style.display = 'block';
        const timerInterval = startProgressTracking();
        pollAnalysisStatus(uploadForm.dataset.statusUrl, timerInterval, submitBtn);
    }

    dropZone.addEventListener('click', function() {
        imageInput.click();
    });

    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, function(e) {
            e.preventDefault();
            e.stopPropagation();
        });
    });

    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, function() {
            dropZone.classList.add('drag-over');
        });
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, function() {
            dropZone.classList.remove('drag-over');
        });
    });

    imageInput.addEventListener('change', function() {
        handleFiles(this.files);
    });

    dropZone.addEventListener('drop', function(e) {
        const files = e.dataTransfer.files;
        imageInput.files = files;
        handleFiles(files);
    });

    if (clearPreview) {
        clearPreview.addEventListener('click', clearPreviewArea);
    }

    if (retryBtn) {
        retryBtn.addEventListener('click', async function() {
            const retryUrl = retryBtn.dataset.retryUrl;
            if (!retryUrl) return;
            retryBtn.disabled = true;
            const retryContainer = document.getElementById('retry-container');
            if (retryContainer) retryContainer.style.display = 'none';
            const timerInterval = startProgressTracking();
            try {
                const csrf = getCSRFToken();
                const response = await fetch(retryUrl, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': csrf,
                    }
                });
                const result = await response.json();
                if (!response.ok || !result.success) {
                    throw new Error(result.error || 'Could not restart analysis.');
                }
                pollAnalysisStatus(result.status_url, timerInterval, submitBtn);
            } catch (error) {
                clearInterval(timerInterval);
                showNotification(error.message || 'Retry failed.', 'danger');
                resetSubmitButton(submitBtn);
            } finally {
                retryBtn.disabled = false;
            }
        });
    }

    if (uploadForm) {
        uploadForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            if (!imageInput.files.length) return;

            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Processing...';
            }
            if (progressSection) progressSection.style.display = 'block';
            const retryContainer = document.getElementById('retry-container');
            if (retryContainer) retryContainer.style.display = 'none';

            const timerInterval = startProgressTracking();
            updateProgressUI('loading', 5, 'Uploading image...');

            try {
                const response = await fetch(uploadForm.dataset.uploadUrl, {
                    method: 'POST',
                    body: new FormData(uploadForm),
                    headers: { 'X-Requested-With': 'XMLHttpRequest' }
                });
                const result = await response.json();

                if (!response.ok || !result.success) {
                    throw new Error(result.error || getFormError(result.errors));
                }

                pollAnalysisStatus(result.status_url, timerInterval, submitBtn);
            } catch (error) {
                clearInterval(timerInterval);
                showNotification(error.message || 'Image upload failed. Please try again.', 'danger');
                resetSubmitButton(submitBtn);
                if (progressSection) progressSection.style.display = 'none';
            }
        });
    }
}

function resetSubmitButton(submitBtn) {
    if (!submitBtn) return;
    const imageInput = document.getElementById('image-input');
    submitBtn.disabled = !(imageInput && imageInput.files && imageInput.files.length > 0);
    submitBtn.innerHTML = '<i class="bi bi-robot"></i> Analyze with AI';
}

function startProgressTracking() {
    const processingTime = document.getElementById('processing-time');
    const progressBar = document.getElementById('progress-bar');
    if (progressBar) progressBar.style.width = '5%';

    const startTime = Date.now();
    return setInterval(function() {
        const elapsed = (Date.now() - startTime) / 1000;
        if (processingTime) processingTime.textContent = elapsed.toFixed(1) + 's';
    }, 500);
}

function updateProgressUI(stage, percent, message) {
    const progressBar = document.getElementById('progress-bar');
    const progressNote = document.getElementById('progress-note');
    const progressTitle = document.getElementById('progress-title');

    if (progressBar && typeof percent === 'number') {
        progressBar.style.width = Math.max(5, Math.min(100, percent)) + '%';
    }
    if (progressNote && message) {
        progressNote.textContent = message;
    }
    if (progressTitle) {
        if (stage === 'failed') {
            progressTitle.innerHTML = '<i class="bi bi-exclamation-triangle text-danger"></i> Analysis Failed';
        } else if (stage === 'completed') {
            progressTitle.innerHTML = '<i class="bi bi-check-circle text-success"></i> Complete!';
        } else {
            progressTitle.innerHTML = '<i class="bi bi-arrow-repeat"></i> Processing...';
        }
    }

    const mappedStage = stage === 'scene' ? 'analysis' : stage;
    const currentIdx = STAGE_ORDER.indexOf(stage);
    document.querySelectorAll('#progress-stages .stage').forEach(el => {
        const elStage = el.dataset.stage;
        const elIdx = STAGE_ORDER.indexOf(elStage);
        const icon = el.querySelector('i');
        el.classList.remove('active', 'processing');

        if (stage === 'completed' || (currentIdx > -1 && elIdx > -1 && elIdx < currentIdx)) {
            el.classList.add('active');
            if (icon) icon.className = 'bi bi-check-circle-fill';
        } else if (elStage === mappedStage) {
            el.classList.add('processing');
            if (icon) icon.className = 'bi bi-arrow-repeat';
        } else {
            if (icon) icon.className = 'bi bi-circle';
        }
    });
}

async function pollAnalysisStatus(statusUrl, timerInterval, submitBtn) {
    const retryContainer = document.getElementById('retry-container');
    const retryBtn = document.getElementById('retry-btn');

    try {
        while (true) {
            const response = await fetch(statusUrl, {
                headers: { 'Accept': 'application/json' },
                cache: 'no-store'
            });
            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error || 'Could not retrieve analysis status.');
            }
            if (result.status === 'completed') {
                clearInterval(timerInterval);
                updateProgressUI('completed', 100, 'Analysis complete! Opening results...');
                window.location.assign(result.result_url);
                return;
            }
            if (result.status === 'failed') {
                clearInterval(timerInterval);
                updateProgressUI('failed', 0, result.error || 'Image analysis failed.');
                if (result.retry_url && retryContainer && retryBtn) {
                    retryBtn.dataset.retryUrl = result.retry_url;
                    retryContainer.style.display = 'block';
                }
                showNotification(result.error || 'Image analysis failed. Please try again.', 'danger');
                resetSubmitButton(submitBtn);
                return;
            }
            if (result.stale) {
                clearInterval(timerInterval);
                updateProgressUI('failed', 0, result.message || 'Analysis was interrupted.');
                if (result.retry_url && retryContainer && retryBtn) {
                    retryBtn.dataset.retryUrl = result.retry_url;
                    retryContainer.style.display = 'block';
                }
                showNotification(result.message || 'Analysis was interrupted. Click Retry.', 'warning');
                resetSubmitButton(submitBtn);
                return;
            }

            const stage = result.stage || (result.status === 'pending' ? 'loading' : 'caption');
            const pct = typeof result.progress === 'number' ? result.progress : (result.status === 'pending' ? 8 : 25);
            const msg = result.message || (
                result.status === 'pending'
                    ? 'Queued for AI analysis...'
                    : 'AI is analyzing your image (first run loads local models into memory)...'
            );
            updateProgressUI(stage, pct, msg);

            await new Promise(resolve => setTimeout(resolve, 1200));
        }
    } catch (error) {
        clearInterval(timerInterval);
        updateProgressUI('failed', 0, error.message || 'Could not complete image analysis.');
        showNotification(error.message || 'Could not complete image analysis.', 'danger');
        resetSubmitButton(submitBtn);
    }
}

function getFormError(errors) {
    if (!errors) return 'Image upload failed. Please check the selected file.';
    const messages = Object.values(errors).flatMap(fieldErrors =>
        fieldErrors.map(error => error.message)
    );
    return messages.join(' ') || 'Image upload failed. Please check the selected file.';
}

function handleFiles(files) {
    if (!files || files.length === 0) return;

    const file = files[0];
    const previewSection = document.getElementById('preview-section');
    const previewImage = document.getElementById('preview-image');
    const fileName = document.getElementById('file-name');
    const fileType = document.getElementById('file-type');
    const fileSize = document.getElementById('file-size');
    const fileDimensions = document.getElementById('file-dimensions');
    const submitBtn = document.getElementById('submit-btn');

    if (!file.type.startsWith('image/')) {
        showNotification('Please select an image file.', 'danger');
        return;
    }

    if (file.size > 10 * 1024 * 1024) {
        showNotification('File size exceeds 10MB limit.', 'danger');
        return;
    }

    const reader = new FileReader();
    reader.onload = function(e) {
        const img = new Image();
        img.onload = function() {
            if (previewImage) previewImage.src = e.target.result;
            if (previewSection) previewSection.style.display = 'block';
            if (fileName) fileName.textContent = file.name;
            if (fileType) fileType.textContent = file.type || 'image/' + file.name.split('.').pop();
            if (fileSize) fileSize.textContent = formatBytes(file.size);
            if (fileDimensions) fileDimensions.textContent = img.width + ' × ' + img.height;
            if (submitBtn) submitBtn.disabled = false;
        };
        img.src = e.target.result;
    };
    reader.readAsDataURL(file);
}

function clearPreviewArea() {
    const imageInput = document.getElementById('image-input');
    const previewSection = document.getElementById('preview-section');
    const previewImage = document.getElementById('preview-image');
    const fileName = document.getElementById('file-name');
    const fileType = document.getElementById('file-type');
    const fileSize = document.getElementById('file-size');
    const fileDimensions = document.getElementById('file-dimensions');
    const submitBtn = document.getElementById('submit-btn');

    if (imageInput) imageInput.value = '';
    if (previewImage) previewImage.src = '';
    if (previewSection) previewSection.style.display = 'none';
    if (fileName) fileName.textContent = '-';
    if (fileType) fileType.textContent = '-';
    if (fileSize) fileSize.textContent = '-';
    if (fileDimensions) fileDimensions.textContent = '-';
    if (submitBtn) submitBtn.disabled = true;
}

function formatBytes(bytes, decimals = 2) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
}

function getCSRFToken() {
    return document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';
}

function showNotification(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed top-0 end-0 m-3`;
    alertDiv.setAttribute('role', 'alert');
    alertDiv.style.zIndex = '9999';
    alertDiv.appendChild(document.createTextNode(message));

    const closeButton = document.createElement('button');
    closeButton.type = 'button';
    closeButton.className = 'btn-close';
    closeButton.setAttribute('aria-label', 'Close');
    closeButton.addEventListener('click', function() {
        alertDiv.remove();
    });
    alertDiv.appendChild(closeButton);

    document.body.appendChild(alertDiv);
    setTimeout(function() {
        alertDiv.remove();
    }, 6000);
}
