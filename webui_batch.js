const prepareAll = document.getElementById('prepare_all');
const exportReady = document.getElementById('export_ready');
const batchMessage = document.getElementById('batch_message');
const cardList = document.getElementById('video_tasks');
const singleVideo = document.getElementById('single_video');
const formHome = document.getElementById('form_home');
const cards = new Map();
let editing = null;
let requesting = false;
let statusVersion = 0;
let initialStatus = false;

const stateLabels = {
  queued: 'Đang xếp hàng',
  prepare: 'Đang nhận dạng lời thoại',
  prepare_failed: 'Nhận dạng thất bại',
  waiting: 'Chờ JSON bản dịch',
  supplement: 'Cần bổ sung bản dịch',
  repair: 'Cần rút gọn một câu',
  ready: 'Sẵn sàng xuất',
  finish: 'Đang xuất',
  finish_failed: 'Xuất thất bại',
  source_changed: 'Video nguồn đã thay đổi',
  completed: 'Đã hoàn tất',
};
const answerStates = new Set(['waiting', 'repair', 'supplement']);
const prepareStates = new Set([undefined, 'prepare_failed', 'source_changed']);
const editableStates = new Set([...prepareStates, 'completed']);

function canPrepare(card) {
  return prepareStates.has(card.task?.state) || (card.newRun && card.task?.state === 'completed');
}

async function batchAPI(action, body) {
  const url = '/batch-web' + (action ? '/' + action : '');
  const response = await fetch(url, body === undefined ? {cache: 'no-store'} : {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Không kết nối được với TTVideo.');
  return result;
}

function selectedCards() {
  return [...cards.values()].filter(card => card.checkbox.checked && canPrepare(card));
}

function updateBatchButtons() {
  const selected = selectedCards().length;
  const ready = [...cards.values()].filter(card => card.task?.state === 'ready').length;
  prepareAll.disabled = !initialStatus || requesting || selected === 0;
  exportReady.disabled = !initialStatus || requesting || ready === 0;
  prepareAll.textContent = selected ? `Tạo prompt cho ${selected} video` : 'Tạo prompt cho video đã chọn';
  exportReady.textContent = ready ? `Xuất ${ready} video` : 'Xuất video sẵn sàng';
}

function stateFromTask(task) {
  const params = task.params;
  return {
    ...defaults, ...Object.fromEntries(stateIds.filter(key => key in params).map(key => [key, String(params[key])])),
    font_style: task.font_style,
    voice_speed_policy: params.lock_voice_speed ? 'locked' : 'auto',
    output: task.output,
  };
}

function updateSettings(card) {
  const state = videoStates.get(card.name) || defaults;
  const length = state.subtitle_length === 'auto' ? 'Tự gom tối đa 2 dòng' : 'Tối đa 4 tiếng';
  card.settings.textContent = `${state.voice_name} · ${Number(state.voice_speed).toLocaleString('vi')}× · ${length}`;
}

function closeEditor() {
  if (!editing) return;
  saveVideoState();
  updateSettings(editing);
  editing.edit.textContent = 'Chỉnh thông số và xem trước';
  formHome.append(form);
  editing = null;
}

function editVideo(card) {
  if (editing === card) {
    closeEditor();
    return;
  }
  closeEditor();
  if (card.task?.state === 'completed' && !card.newRun) {
    card.newRun = true;
    card.checkbox.checked = true;
  }
  singleVideo.open = false;
  editing = card;
  card.slot.append(form);
  card.edit.textContent = 'Đóng thông số';
  videoSelect.value = card.name;
  selectPreviewVideo();
  renderCard(card);
  updateBatchButtons();
}

function renderCard(card) {
  const task = card.task;
  const state = task?.state;
  card.checkbox.disabled = !canPrepare(card);
  card.edit.hidden = !editableStates.has(state);
  card.translation.hidden = !answerStates.has(state);
  card.download.hidden = state !== 'completed';
  card.retry.hidden = !['prepare_failed', 'finish_failed', 'source_changed'].includes(state);
  card.retry.textContent = state === 'finish_failed' ? 'Thử xuất lại' : 'Tạo lại prompt';
  card.status.className = ['prepare_failed', 'finish_failed', 'source_changed'].includes(state) ? 'task-state err' : 'task-state';
  const label = stateLabels[state] || 'Chưa tạo prompt';
  card.status.textContent = card.prepareError || (task?.message ? `${label} · ${task.message}` : label);
  if (card.prepareError) card.status.classList.add('err');
  if (state === 'completed') {
    card.download.href = '/download/' + encodeURIComponent(task.output);
    card.download.textContent = 'Tải ' + task.output;
  }
  if (card.prompt.value !== (task?.prompt || '')) card.prompt.value = task?.prompt || '';
  card.log.hidden = !task?.log.length;
  if (task?.log.length) card.log.querySelector('pre').textContent = task.log.join('\n');
  updateSettings(card);
}

function applyTask(card, task) {
  if (editing === card && !editableStates.has(task.state)) closeEditor();
  if (task.id !== card.task?.id) {
    videoStates.set(card.name, stateFromTask(task));
    card.newRun = false;
  }
  card.task = task;
  renderCard(card);
}

async function refreshBatch() {
  const version = ++statusVersion;
  try {
    const tasks = await batchAPI('');
    if (version !== statusVersion) return;
    for (const [name, task] of Object.entries(tasks)) {
      const card = cards.get(name);
      if (card && !card.validating) applyTask(card, task);
    }
    initialStatus = true;
    updateBatchButtons();
  } catch (error) {
    if (!initialStatus) batchMessage.textContent = error.message;
  }
}

async function batchAction(action, body, display) {
  requesting = true;
  updateBatchButtons();
  batchMessage.textContent = '';
  try {
    display(await batchAPI(action, body));
    await refreshBatch();
  } catch (error) {
    batchMessage.textContent = error.message;
  } finally {
    requesting = false;
    updateBatchButtons();
  }
}

function prepareCards(selected) {
  if (!selected.length || requesting) return;
  if (editing) {
    if (!form.reportValidity()) return;
    saveVideoState();
  }
  const videos = selected.map(card => {
    if (!card.task || card.newRun) card.answer.value = '';
    card.answerMessage.textContent = '';
    const draft = videoStates.get(card.name) || defaults;
    return Object.fromEntries([['video', card.name], ...stateIds.filter(key => !key.startsWith('preview_'))
      .map(key => [key, draft[key]]).filter(([, value]) => value !== '')]);
  });
  batchAction('prepare', {videos}, results => {
    let count = 0;
    for (const card of selected) {
      const result = results[card.name];
      if (result.error) {
        card.status.textContent = result.error;
        card.status.classList.add('err');
        card.prepareError = result.error;
      } else {
        delete card.prepareError;
        count++;
      }
    }
    if (count) batchMessage.textContent = `Đã xếp hàng nhận dạng ${count} video.`;
  });
}

async function validateAnswer(card) {
  if (card.validating || !answerStates.has(card.task?.state) || !card.answer.value.trim()) return;
  const answer = card.answer.value;
  card.validating = true;
  card.answerMessage.textContent = 'Đang kiểm tra JSON…';
  try {
    const task = await batchAPI('answer', {video: card.name, id: card.task.id, answer});
    if (card.answer.value === answer) card.answer.value = '';
    card.answerMessage.textContent = '';
    applyTask(card, task);
    updateBatchButtons();
  } catch (error) {
    card.answerMessage.textContent = error.message;
  } finally {
    card.validating = false;
    if (card.answer.value && card.answer.value !== answer) validateAnswer(card);
  }
}

const template = document.getElementById('video_task_template');
for (const option of videoSelect.options) {
  if (!option.value) continue;
  const node = template.content.firstElementChild.cloneNode(true);
  const find = selector => node.querySelector(selector);
  const card = {
    name: option.value, checkbox: find('.select-video'), edit: find('.edit-video'),
    slot: find('.editor-slot'), settings: find('.video-settings'), status: find('.task-state'),
    translation: find('.task-translation'), prompt: find('.video-prompt'), answer: find('.video-answer'),
    answerMessage: find('.answer-message'), download: find('.video-download'),
    retry: find('.retry-video'), log: find('.video-log'),
  };
  find('.video-name').textContent = card.name;
  card.checkbox.addEventListener('change', updateBatchButtons);
  card.edit.addEventListener('click', () => editVideo(card));
  card.retry.addEventListener('click', () => {
    if (card.task.state === 'finish_failed') {
      if (!requesting) batchAction('export', {retry: card.task.id}, () => {});
    } else prepareCards([card]);
  });
  find('.copy-prompt').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(card.prompt.value);
      card.answerMessage.textContent = 'Đã sao chép prompt.';
    } catch {
      card.prompt.select();
      card.answerMessage.textContent = 'Dùng phím tắt để sao chép phần đã chọn.';
    }
  });
  card.answer.addEventListener('input', () => {
    clearTimeout(card.answerTimer);
    card.answerMessage.textContent = '';
    card.answerTimer = setTimeout(() => validateAnswer(card), 450);
  });
  cards.set(card.name, card);
  cardList.append(node);
  renderCard(card);
}
if (!cards.size) batchMessage.textContent = 'Chưa có video trong inputs/. Thêm video rồi tải lại trang.';

singleVideo.addEventListener('toggle', () => {
  if (singleVideo.open) {
    closeEditor();
    if (activeVideo !== videoSelect.value || !duration) selectPreviewVideo();
  }
});
form.addEventListener('input', () => {
  if (editing) {
    delete editing.prepareError;
    renderCard(editing);
  }
});
prepareAll.addEventListener('click', () => prepareCards(selectedCards()));
exportReady.addEventListener('click', () => batchAction('export', {}, result => {
  batchMessage.textContent = result.count ? `Đã xếp hàng xuất ${result.count} video.` : 'Chưa có video sẵn sàng xuất.';
}));
refreshBatch();
setInterval(() => {
  if (!requesting) refreshBatch();
}, 1500);
