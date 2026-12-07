export function createPreviewEditor(form, home) {
  const control = id => form.querySelector('#' + id);
  const colorFields = form.querySelectorAll('.subtitle-color-field');

  function syncColorFields() {
    for (const group of colorFields) {
      group.querySelector('input[type=text]').value = group.querySelector('input[type=color]').value.toUpperCase();
    }
  }
  for (const group of colorFields) {
    const picker = group.querySelector('input[type=color]');
    const hex = group.querySelector('input[type=text]');
    picker.addEventListener('input', () => { hex.value = picker.value.toUpperCase(); });
    hex.addEventListener('input', () => {
      if (/^#[0-9a-f]{6}$/i.test(hex.value)) {
        picker.value = hex.value;
        picker.dispatchEvent(new Event('input', {bubbles: true}));
      }
    });
  }
  for (const id of ['subtitle_position', 'font_scale', 'voice_speed', 'voice_volume', 'original_volume']) {
    const input = control(id);
    const out = control('out_' + id);
    input.addEventListener('input', () => out.textContent = input.value);
  }

  const previewBox = control('preview_box');
  const previewFrame = control('preview_frame');
  const previewSub = control('preview_sub');
  const dragHandle = control('preview_drag');
  const subtitlePositionInput = control('subtitle_position');
  const videoSelect = control('video');
  const timeline = control('preview_time');
  const clock = control('preview_clock');
  const frameMessage = control('preview_message');
  const subtitleMessage = control('subtitle_message');
  const exportFields = ['subtitle_color', 'subtitle_background_color', 'subtitle_background',
    'subtitle_position', 'subtitle_length', 'font_scale', 'font_style', 'voice_name', 'voice_speed',
    'voice_speed_policy', 'voice_volume', 'original_volume', 'output'];
  const draftFields = [...exportFields, 'preview_text', 'preview_time'];
  const overlayFields = new Set(['subtitle_position', 'font_scale', 'font_style', 'preview_text',
    'subtitle_color', 'subtitle_background_color', 'subtitle_background']);
  const draftControls = draftFields.map(id => [id, control(id)]);
  const defaults = Object.fromEntries(draftControls.map(([id, input]) => [id, input.value]));
  const drafts = new Map();
  let activeVideo = '', duration = 0, metadataVersion = 0;
  let frameVersion = 0, subtitleVersion = 0;
  let framePending = false, frameBusy = false, subtitlePending = false, subtitleBusy = false;
  let subtitleTimer, drag = null, renderedPosition = .91;

  function saveDraft() {
    if (activeVideo) {
      drafts.set(activeVideo, Object.fromEntries(draftControls.map(([id, input]) => [id, input.value])));
    }
  }

  function settings(name) {
    if (name === activeVideo) saveDraft();
    const draft = drafts.get(name) || defaults;
    return Object.fromEntries(exportFields.map(id => [id, draft[id]]).filter(([, value]) => value !== ''));
  }

  function restoreSettings(name, saved) {
    // Polling can discover a task while its video is being edited.
    // Keep the open draft, and let saved task settings populate closed editors.
    if (name === activeVideo) return;
    const draft = {...(drafts.get(name) || defaults)};
    for (const id of exportFields) {
      draft[id] = saved[id] == null ? defaults[id] : String(saved[id]);
    }
    drafts.set(name, draft);
  }
  function formatTime(value) {
    return Math.floor(value / 60) + ':' + (value % 60).toFixed(1).padStart(4, '0');
  }
  function updateClock() {
    clock.textContent = formatTime(Number(timeline.value)) + ' / ' + formatTime(duration);
  }
  async function responseImage(response) {
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || 'Không tải được ảnh xem trước');
    }
    const url = URL.createObjectURL(await response.blob());
    try {
      const picture = new Image();
      picture.src = url;
      await picture.decode();
      return url;
    } catch (error) { URL.revokeObjectURL(url); throw error; }
  }
  function showImage(element, url) {
    const old = element.getAttribute('src');
    element.src = url;
    element.hidden = false;
    if (old) URL.revokeObjectURL(old);
  }
  function clearImage(element) {
    const old = element.getAttribute('src');
    element.removeAttribute('src');
    element.hidden = true;
    if (old) URL.revokeObjectURL(old);
  }
  function queueFrame() {
    frameVersion++;
    framePending = true;
    previewBox.classList.add('loading');
    frameMessage.textContent = 'Đang tải khung hình…';
    updateClock();
    saveDraft();
    loadFrame();
  }
  async function loadFrame() {
    if (frameBusy || !framePending || timeline.disabled) return;
    frameBusy = true;
    framePending = false;
    const version = frameVersion;
    const query = new URLSearchParams({name: activeVideo, time: timeline.value});
    try {
      const url = await responseImage(await fetch('/preview-frame?' + query));
      if (version !== frameVersion) URL.revokeObjectURL(url);
      else {
        showImage(previewFrame, url);
        previewBox.classList.remove('loading');
        frameMessage.textContent = '';
      }
    } catch (error) {
      if (version === frameVersion) {
        clearImage(previewFrame);
        frameMessage.textContent = 'Lỗi xem trước: ' + error.message;
      }
    } finally { frameBusy = false; if (framePending) loadFrame(); }
  }
  function queueSubtitle() {
    subtitleVersion++;
    subtitlePending = true;
    subtitleMessage.textContent = 'Đang cập nhật phụ đề mẫu…';
    saveDraft();
    clearTimeout(subtitleTimer);
    subtitleTimer = setTimeout(loadSubtitle, 100);
  }
  async function loadSubtitle() {
    if (subtitleBusy || !subtitlePending || timeline.disabled) return;
    subtitlePending = false;
    subtitleBusy = true;
    const version = subtitleVersion;
    const position = Number(subtitlePositionInput.value);
    const query = new URLSearchParams({name: activeVideo, position,
      scale: control('font_scale').value,
      font: control('font_style').value,
      subtitle_color: control('subtitle_color').value,
      subtitle_background_color: control('subtitle_background_color').value,
      subtitle_background: control('subtitle_background').value,
      text: control('preview_text').value});
    try {
      const response = await fetch('/preview-subtitle?' + query);
      const bounds = JSON.parse(response.headers.get('X-Subtitle-Bounds') || 'null');
      const url = await responseImage(response);
      if (version !== subtitleVersion) URL.revokeObjectURL(url);
      else {
        showImage(previewSub, url);
        previewSub.style.transform = '';
        renderedPosition = position;
        const [left, top, right, bottom] = bounds;
        Object.assign(dragHandle.style, {left: (left * 100) + '%', top: (top * 100) + '%',
          width: ((right - left) * 100) + '%', height: ((bottom - top) * 100) + '%'});
        dragHandle.hidden = false;
        subtitleMessage.textContent = '';
      }
    } catch (error) {
      if (version === subtitleVersion) {
        clearImage(previewSub);
        dragHandle.hidden = true;
        subtitleMessage.textContent = 'Phụ đề mẫu: ' + error.message;
      }
    } finally { subtitleBusy = false; if (subtitlePending) loadSubtitle(); }
  }
  function setPosition(position) {
    const min = Number(subtitlePositionInput.min), max = Number(subtitlePositionInput.max);
    subtitlePositionInput.value = Math.max(min, Math.min(max, position)).toFixed(2);
    control('out_subtitle_position').textContent = subtitlePositionInput.value;
    previewSub.style.transform = 'translateY(' + ((Number(subtitlePositionInput.value) - renderedPosition) * 100) + '%)';
    queueSubtitle();
  }
  dragHandle.addEventListener('pointerdown', event => {
    if (event.button !== 0) return;
    event.preventDefault();
    drag = {y: event.clientY, position: Number(subtitlePositionInput.value)};
    dragHandle.setPointerCapture(event.pointerId);
  });
  dragHandle.addEventListener('pointermove', event => {
    if (!drag) return;
    setPosition(drag.position + (event.clientY - drag.y) / previewBox.getBoundingClientRect().height);
  });
  for (const name of ['pointerup', 'pointercancel', 'lostpointercapture']) {
    dragHandle.addEventListener(name, () => { drag = null; });
  }
  dragHandle.addEventListener('keydown', event => {
    if (!['ArrowUp', 'ArrowDown'].includes(event.key)) return;
    event.preventDefault();
    setPosition(Number(subtitlePositionInput.value) + (event.key === 'ArrowUp' ? -.01 : .01));
  });
  for (const [id, input] of draftControls) {
    if (id === 'preview_time') continue;
    input.addEventListener('input', () => {
      if (id === 'subtitle_position') setPosition(Number(subtitlePositionInput.value));
      else if (overlayFields.has(id)) queueSubtitle();
      else saveDraft();
    });
  }
  timeline.addEventListener('input', queueFrame);
  function resetPreview() {
    metadataVersion++;
    frameVersion++;
    subtitleVersion++;
    framePending = false;
    subtitlePending = false;
    clearTimeout(subtitleTimer);
    drag = null;
    timeline.disabled = true;
    clearImage(previewFrame);
    clearImage(previewSub);
    dragHandle.hidden = true;
    previewSub.style.transform = '';
    previewBox.classList.add('loading');
    duration = 0;
    frameMessage.textContent = '';
    subtitleMessage.textContent = '';
  }

  async function open(name = videoSelect.value, mount = home) {
    saveDraft();
    if (form.parentElement !== mount) mount.append(form);
    videoSelect.value = name;
    activeVideo = videoSelect.value;
    resetPreview();
    const version = metadataVersion;
    const state = drafts.get(activeVideo) || defaults;
    timeline.max = String(Math.max(0, Number(state.preview_time)));
    for (const [id, input] of draftControls) {
      input.value = state[id];
      const out = control('out_' + id);
      if (out) out.textContent = input.value;
    }
    syncColorFields();
    updateClock();
    if (!activeVideo) { frameMessage.textContent = 'Chưa có video để xem trước.'; return; }
    frameMessage.textContent = 'Đang đọc thông tin video…';
    try {
      const response = await fetch('/video-info?' + new URLSearchParams({name: activeVideo}));
      const info = await response.json();
      if (!response.ok) throw new Error(info.error || 'Không đọc được video');
      if (version !== metadataVersion) return;
      duration = info.duration;
      previewBox.style.aspectRatio = info.width + ' / ' + info.height;
      timeline.max = String(duration);
      timeline.value = String(Math.min(duration, Number(state.preview_time)));
      timeline.disabled = false;
      queueFrame();
      queueSubtitle();
    } catch (error) {
      if (version === metadataVersion) frameMessage.textContent = 'Lỗi xem trước: ' + error.message;
    }
  }

  function close() {
    saveDraft();
    activeVideo = '';
    resetPreview();
    if (form.parentElement !== home) home.append(form);
  }

  videoSelect.addEventListener('change', () => open(videoSelect.value, form.parentElement));
  return {
    videos: [...videoSelect.options].map(option => option.value).filter(Boolean),
    open, close, settings, restoreSettings,
  };
}
