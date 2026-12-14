import { h, fmt } from '../dom.js';
import { icon } from '../icons.js';
import { api } from '../api.js';
import { badge, field, toast, toastError } from '../ui.js';

const PROVIDER_META = {
  gemini: { name: 'Google Gemini', keyField: 'gemini_api_key', modelField: 'gemini_model', defaultModel: 'gemini-2.5-flash' },
  anthropic: { name: 'Anthropic Claude', keyField: 'anthropic_api_key', modelField: 'anthropic_model', defaultModel: 'claude-haiku-4-5' },
  openai: { name: 'OpenAI', keyField: 'openai_api_key', modelField: 'openai_model', defaultModel: 'gpt-4o-mini' },
  custom: { name: 'Własny endpoint', keyField: 'custom_llm_api_key', modelField: 'custom_llm_model', defaultModel: 'google/gemini-2.5-flash' }
};

const MODEL_PRESETS = {
  gemini: ['gemini-2.5-flash', 'gemini-2.5-pro', 'gemini-3.5-flash-lite'],
  anthropic: ['claude-haiku-4-5', 'claude-sonnet-4-5'],
  openai: ['gpt-6-luna', 'gpt-4o-mini', 'gpt-4.1-mini', 'gpt-4.1'],
  openrouter: ['google/gemini-2.5-flash', 'anthropic/claude-haiku-4-5', 'openai/gpt-4o-mini'],
  xai: ['grok-2-vision-1212', 'grok-3-mini'],
  groq: ['meta-llama/llama-4-scout-17b-16e-instruct'],
  custom: ['google/gemini-2.5-flash', 'llama3.2-vision', 'deepseek-chat']
};

const CUSTOM_PRESETS = [
  { label: 'Ollama lokalnie', baseUrl: 'http://localhost:11434/v1', model: 'llama3.2-vision' },
  { label: 'OpenRouter', baseUrl: 'https://openrouter.ai/api/v1', model: 'google/gemini-2.5-flash' },
  { label: 'xAI / Grok', baseUrl: 'https://api.x.ai/v1', model: 'grok-2-vision-1212' },
  { label: 'Groq', baseUrl: 'https://api.groq.com/openai/v1', model: 'meta-llama/llama-4-scout-17b-16e-instruct' },
  { label: 'DeepSeek', baseUrl: 'https://api.deepseek.com/v1', model: 'deepseek-chat' }
];

function detectApiKey(rawKey) {
  const k = String(rawKey || '').trim();
  if (!k) return null;
  if (k.startsWith('http://') || k.startsWith('https://')) {
    return {
      provider: 'custom',
      presetKey: 'custom',
      label: 'Własny endpoint / Ollama',
      defaultModel: 'llama3.2-vision',
      baseUrl: k
    };
  }
  if (k.startsWith('AIza')) {
    return {
      provider: 'gemini',
      presetKey: 'gemini',
      label: 'Google Gemini',
      defaultModel: 'gemini-2.5-flash',
      baseUrl: null
    };
  }
  if (k.startsWith('sk-ant-')) {
    return {
      provider: 'anthropic',
      presetKey: 'anthropic',
      label: 'Anthropic Claude',
      defaultModel: 'claude-haiku-4-5',
      baseUrl: null
    };
  }
  if (k.startsWith('sk-or-')) {
    return {
      provider: 'custom',
      presetKey: 'openrouter',
      label: 'OpenRouter',
      defaultModel: 'google/gemini-2.5-flash',
      baseUrl: 'https://openrouter.ai/api/v1'
    };
  }
  if (k.startsWith('xai-')) {
    return {
      provider: 'custom',
      presetKey: 'xai',
      label: 'xAI / Grok',
      defaultModel: 'grok-3-mini',
      baseUrl: 'https://api.x.ai/v1'
    };
  }
  if (k.startsWith('gsk_')) {
    return {
      provider: 'custom',
      presetKey: 'groq',
      label: 'Groq',
      defaultModel: 'llama-3.3-70b-versatile',
      baseUrl: 'https://api.groq.com/openai/v1'
    };
  }
  if (k.startsWith('sk-')) {
    return {
      provider: 'openai',
      presetKey: 'openai',
      label: 'OpenAI',
      defaultModel: 'gpt-6-luna',
      baseUrl: null
    };
  }
  return {
    provider: 'custom',
    presetKey: 'custom',
    label: 'Własny klucz (OpenAI-compatible)',
    defaultModel: 'google/gemini-2.5-flash',
    baseUrl: null
  };
}

function formatDbSize(sizeKb) {
  const kb = Number(sizeKb) || 0;
  if (kb >= 1024) return `${(kb / 1024).toFixed(2)} MB`;
  return `${fmt.num(kb)} KB`;
}

export async function mountSettingsContent(root, { inModal = false } = {}) {
  let data = await api.get('/settings');

  const quick = {
    apiKey: '',
    model: '',
    modelEdited: false,
    reveal: false,
    saving: false
  };

  const adv = {
    baseUrl: data?.providers?.custom?.base_url || 'http://localhost:11434/v1',
    apiKey: '',
    model: data?.providers?.custom?.model || 'llama3.2-vision',
    reveal: false,
    saving: false
  };

  const testState = {
    gemini: null,
    anthropic: null,
    openai: null,
    custom: null
  };

  const ksefState = {
    env: data?.ksef?.env || 'test',
    nip: data?.ksef?.nip || '',
    token: '',
    saving: false,
    testing: false,
    testResult: null
  };

  let modeBusy = false;

  const modeSlot = h('div');
  const quickSlot = h('div');
  const savedSlot = h('div');
  const ksefSlot = h('div');
  const advSlot = h('div');
  const dbSlot = h('div');

  function syncAdvFromServer() {
    const c = data?.providers?.custom || {};
    if (c.base_url) adv.baseUrl = c.base_url;
    if (c.model) adv.model = c.model;
  }

  function configuredProviders() {
    const provs = data?.providers || {};
    return ['gemini', 'anthropic', 'openai', 'custom'].filter((id) => Boolean(provs[id]?.configured));
  }

  async function setMode(nextProvider) {
    if (modeBusy) return;
    modeBusy = true;
    paintMode();
    try {
      data = await api.put('/settings', { llm_provider: nextProvider });
      paintAll();
      toast(nextProvider === 'none' ? 'Przełączono na tryb lokalny (bez klucza)' : 'Włączono zapisany klucz API', 'ok');
    } catch (err) {
      toastError(err);
    } finally {
      modeBusy = false;
      paintMode();
    }
  }

  async function saveQuickKey() {
    const cleanKey = quick.apiKey.trim();
    if (!cleanKey || quick.saving) {
      if (!cleanKey) toast('Wklej klucz API', 'crit');
      return;
    }
    const detected = detectApiKey(cleanKey);
    const modelVal = quick.model.trim() || detected.defaultModel;

    const payload = {
      quick_api_key: cleanKey,
      quick_model: modelVal
    };
    if (detected.baseUrl) {
      payload.quick_base_url = detected.baseUrl;
    }

    quick.saving = true;
    paintQuickBox();
    try {
      data = await api.put('/settings', payload);
      quick.apiKey = '';
      quick.model = '';
      quick.modelEdited = false;
      syncAdvFromServer();
      paintAll();
      toast(`Zapisano klucz: ${detected.label}`, 'ok');
    } catch (err) {
      toastError(err);
    } finally {
      quick.saving = false;
      paintQuickBox();
    }
  }

  async function saveAdvanced() {
    if (adv.saving) return;
    if (!adv.baseUrl.trim()) {
      toast('Podaj adres URL endpointu', 'crit');
      return;
    }
    if (!adv.model.trim()) {
      toast('Podaj nazwę modelu', 'crit');
      return;
    }
    adv.saving = true;
    paintAdvanced();
    try {
      const payload = {
        llm_provider: 'custom',
        custom_llm_base_url: adv.baseUrl.trim(),
        custom_llm_model: adv.model.trim()
      };
      if (adv.apiKey.trim()) payload.custom_llm_api_key = adv.apiKey.trim();
      data = await api.put('/settings', payload);
      adv.apiKey = '';
      syncAdvFromServer();
      paintAll();
      toast('Zapisano własny endpoint', 'ok');
    } catch (err) {
      toastError(err);
    } finally {
      adv.saving = false;
      paintAdvanced();
    }
  }

  async function clearKey(providerId) {
    try {
      data = await api.put('/settings', { clear_keys: [providerId] });
      testState[providerId] = null;
      paintAll();
      toast('Usunięto klucz API');
    } catch (err) {
      toastError(err);
    }
  }

  async function testProvider(providerId) {
    testState[providerId] = { loading: true };
    paintSavedKeys();
    paintAdvanced();
    try {
      const res = await api.post('/settings/test-llm', { provider: providerId });
      testState[providerId] = {
        loading: false,
        ok: Boolean(res?.ok),
        latency_ms: res?.latency_ms,
        model: res?.model || '',
        message: res?.message || (res?.ok ? 'Połączenie poprawne' : 'Test nie powiódł się')
      };
    } catch (err) {
      testState[providerId] = {
        loading: false,
        ok: false,
        message: err?.message || 'Błąd połączenia'
      };
    }
    paintSavedKeys();
    paintAdvanced();
  }

  function renderTestFeedback(providerId) {
    const t = testState[providerId];
    if (!t) return null;
    if (t.loading) return h('span', { class: 'test-feedback tone-neutral' }, 'Testowanie...');
    if (t.ok) {
      const parts = ['OK'];
      if (t.latency_ms != null) parts.push(`${fmt.num(t.latency_ms)} ms`);
      return h('span', { class: 'test-feedback tone-ok' }, icon('check', 12), parts.join(' · '));
    }
    return h('span', { class: 'test-feedback tone-crit' }, icon('alertCircle', 12), t.message || 'Błąd');
  }

  function paintMode() {
    const keyless = Boolean(data?.keyless_mode) || !data?.active_provider || data.active_provider === 'none';
    const saved = configuredProviders();
    const activeName = PROVIDER_META[data?.active_provider]?.name || data?.active_provider || '';

    modeSlot.replaceChildren(
      h(
        'div',
        { class: 'settings-mode-bar' },
        h(
          'div',
          { class: 'settings-mode-info' },
          keyless
            ? badge('Tryb lokalny (bez klucza)', 'ok', 'check')
            : badge(`Aktywny: ${activeName}`, 'accent', 'zap'),
          !keyless && data?.active_model && badge(data.active_model, 'neutral')
        ),
        h(
          'div',
          { class: 'sub-tabs', role: 'tablist', 'aria-label': 'Tryb pracy' },
          h(
            'button',
            {
              type: 'button',
              role: 'tab',
              class: 'sub-tab',
              disabled: modeBusy,
              'aria-selected': String(keyless),
              onclick: () => {
                if (!keyless) setMode('none');
              }
            },
            'Tryb lokalny (bez klucza)'
          ),
          h(
            'button',
            {
              type: 'button',
              role: 'tab',
              class: 'sub-tab',
              disabled: modeBusy || saved.length === 0,
              title: saved.length === 0 ? 'Najpierw dodaj klucz API poniżej' : 'Użyj zapisanego klucza API',
              'aria-selected': String(!keyless),
              onclick: () => {
                if (keyless && saved.length > 0) setMode('auto');
              }
            },
            'Używaj zapisanego klucza'
          )
        )
      )
    );
  }

  function paintQuickBox() {
    const detected = detectApiKey(quick.apiKey);
    const listId = 'quick-model-presets';
    const presets = detected ? (MODEL_PRESETS[detected.presetKey] || MODEL_PRESETS.custom) : [];

    const detectBadgeSlot = h('div', { class: 'settings-detect-row' });
    const modelDatalist = h('datalist', { id: listId });
    const modelInput = h('input', {
      type: 'text',
      class: 'input',
      list: listId,
      placeholder: detected ? detected.defaultModel : 'Model (opcjonalnie)',
      value: quick.model,
      oninput: (e) => {
        quick.model = e.target.value;
        quick.modelEdited = Boolean(e.target.value.trim());
      },
      onkeydown: (e) => {
        if (e.key === 'Enter') {
          e.preventDefault();
          saveQuickKey();
        }
      }
    });

    const saveBtn = h(
      'button',
      {
        type: 'button',
        class: 'btn btn-primary',
        disabled: quick.saving || !quick.apiKey.trim(),
        onclick: saveQuickKey
      },
      icon('key', 14),
      quick.saving ? 'Zapisywanie...' : 'Zapisz klucz'
    );

    function updateDetectionUI() {
      const d = detectApiKey(quick.apiKey);
      saveBtn.disabled = quick.saving || !quick.apiKey.trim();
      if (!d) {
        detectBadgeSlot.replaceChildren(
          h('span', { class: 'section-meta' }, 'Opcjonalny klucz do odczytu zdjęć faktur i paragonów. Klucze zostają wyłącznie lokalnie w pliku .env.')
        );
        modelInput.placeholder = 'Model (dobierze się automatycznie)';
        modelDatalist.replaceChildren();
        return;
      }
      if (!quick.modelEdited) {
        quick.model = d.defaultModel;
        modelInput.value = d.defaultModel;
      }
      modelInput.placeholder = d.defaultModel;
      const list = MODEL_PRESETS[d.presetKey] || MODEL_PRESETS.custom;
      modelDatalist.replaceChildren(...list.map((m) => h('option', { value: m })));
      detectBadgeSlot.replaceChildren(
        ...[
          badge(`Wykryto: ${d.label}`, 'accent', 'zap'),
          d.baseUrl && h('span', { class: 'section-meta' }, d.baseUrl)
        ].filter(Boolean)
      );
    }

    const keyInput = h('input', {
      type: quick.reveal ? 'text' : 'password',
      class: 'input input-secret',
      autocomplete: 'off',
      spellcheck: 'false',
      placeholder: 'Wklej dowolny klucz API (Gemini, Anthropic, OpenAI, OpenRouter, xAI, Groq)',
      value: quick.apiKey,
      oninput: (e) => {
        quick.apiKey = e.target.value;
        if (!quick.apiKey.trim()) {
          quick.model = '';
          quick.modelEdited = false;
          modelInput.value = '';
        }
        updateDetectionUI();
      },
      onkeydown: (e) => {
        if (e.key === 'Enter') {
          e.preventDefault();
          saveQuickKey();
        }
      }
    });

    const toggleEyeBtn = h(
      'button',
      {
        type: 'button',
        class: 'secret-toggle',
        title: quick.reveal ? 'Ukryj klucz' : 'Pokaż klucz',
        'aria-label': quick.reveal ? 'Ukryj klucz' : 'Pokaż klucz',
        onclick: () => {
          quick.reveal = !quick.reveal;
          keyInput.type = quick.reveal ? 'text' : 'password';
          toggleEyeBtn.replaceChildren(icon(quick.reveal ? 'eyeOff' : 'eye', 15));
        }
      },
      icon(quick.reveal ? 'eyeOff' : 'eye', 15)
    );

    modelDatalist.replaceChildren(...presets.map((m) => h('option', { value: m })));
    updateDetectionUI();

    quickSlot.replaceChildren(
      h(
        'section',
        { class: 'settings-key-box' },
        field(
          'Klucz API',
          h('div', { class: 'secret-wrap' }, keyInput, toggleEyeBtn)
        ),
        detectBadgeSlot,
        h(
          'div',
          { class: 'settings-key-row' },
          h('div', { class: 'settings-model-col' }, modelDatalist, field('Model', modelInput)),
          saveBtn
        )
      )
    );
  }

  function paintSavedKeys() {
    const saved = configuredProviders();
    if (!saved.length) {
      savedSlot.replaceChildren();
      return;
    }
    const activeProv = data?.active_provider || 'none';
    savedSlot.replaceChildren(
      h(
        'section',
        { class: 'settings-saved-section' },
        h('div', { class: 'field-label' }, `Zapisane klucze (${saved.length})`),
        h(
          'div',
          { class: 'settings-saved-list' },
          saved.map((id) => {
            const info = data?.providers?.[id] || {};
            const meta = PROVIDER_META[id] || { name: id };
            const isActive = activeProv === id;
            const testing = Boolean(testState[id]?.loading);
            return h(
              'div',
              { class: ['settings-saved-row', isActive && 'is-active'] },
              h(
                'div',
                { class: 'settings-saved-main' },
                h(
                  'div',
                  { class: 'settings-saved-top' },
                  h('strong', { class: 'settings-saved-name' }, meta.name),
                  isActive && badge('Aktywny', 'accent'),
                  info.model && h('span', { class: 'section-meta' }, info.model)
                ),
                h(
                  'div',
                  { class: 'settings-saved-meta' },
                  h('span', { class: 'masked-key-chip' }, icon('key', 12), info.masked_key || 'Skonfigurowany'),
                  renderTestFeedback(id)
                )
              ),
              h(
                'div',
                { class: 'settings-saved-actions' },
                !isActive &&
                  h(
                    'button',
                    {
                      type: 'button',
                      class: 'btn btn-ghost btn-sm',
                      onclick: () => setMode(id)
                    },
                    'Użyj'
                  ),
                h(
                  'button',
                  {
                    type: 'button',
                    class: 'btn btn-soft btn-sm',
                    disabled: testing,
                    onclick: () => testProvider(id)
                  },
                  icon('zap', 12),
                  testing ? 'Test...' : 'Testuj'
                ),
                h(
                  'button',
                  {
                    type: 'button',
                    class: 'btn btn-ghost btn-icon',
                    title: 'Usuń klucz',
                    'aria-label': `Usuń klucz ${meta.name}`,
                    onclick: () => clearKey(id)
                  },
                  icon('trash', 14)
                )
              )
            );
          })
        )
      )
    );
  }

  function paintAdvanced() {
    const customTesting = Boolean(testState.custom?.loading);
    const urlInput = h('input', {
      type: 'url',
      class: 'input',
      placeholder: 'http://localhost:11434/v1',
      value: adv.baseUrl,
      oninput: (e) => { adv.baseUrl = e.target.value; }
    });
    const modelInput = h('input', {
      type: 'text',
      class: 'input',
      placeholder: 'np. llama3.2-vision',
      value: adv.model,
      oninput: (e) => { adv.model = e.target.value; }
    });
    const keyInput = h('input', {
      type: adv.reveal ? 'text' : 'password',
      class: 'input input-secret',
      autocomplete: 'off',
      placeholder: 'Opcjonalny dla lokalnego Ollama',
      value: adv.apiKey,
      oninput: (e) => { adv.apiKey = e.target.value; }
    });

    const existingOpen = advSlot.querySelector('details')?.open || false;

    advSlot.replaceChildren(
      h(
        'details',
        { class: 'settings-advanced', open: existingOpen || null },
        h(
          'summary',
          { class: 'settings-advanced-sum' },
          icon('plug', 14),
          'Zaawansowane (własny adres URL / lokalny Ollama)',
          icon('chevronDown', 13)
        ),
        h(
          'div',
          { class: 'settings-advanced-body' },
          h(
            'div',
            { class: 'preset-chips' },
            CUSTOM_PRESETS.map((p) =>
              h(
                'button',
                {
                  type: 'button',
                  class: 'chip chip-xs',
                  'aria-pressed': String(adv.baseUrl.trim() === p.baseUrl),
                  onclick: () => {
                    adv.baseUrl = p.baseUrl;
                    adv.model = p.model;
                    urlInput.value = p.baseUrl;
                    modelInput.value = p.model;
                    paintAdvanced();
                  }
                },
                p.label
              )
            )
          ),
          h(
            'div',
            { class: 'form-grid' },
            field('Adres URL (Base URL)', urlInput),
            field('Model', modelInput),
            field('Klucz API (opcjonalnie)', keyInput, true)
          ),
          h(
            'div',
            { class: 'settings-adv-foot' },
            h(
              'button',
              { type: 'button', class: 'btn btn-soft btn-sm', disabled: customTesting, onclick: () => testProvider('custom') },
              icon('zap', 13),
              customTesting ? 'Testowanie...' : 'Testuj endpoint'
            ),
            renderTestFeedback('custom'),
            h(
              'button',
              { type: 'button', class: 'btn btn-primary btn-sm', style: { marginLeft: 'auto' }, disabled: adv.saving, onclick: saveAdvanced },
              icon('check', 13),
              adv.saving ? 'Zapisywanie...' : 'Zapisz endpoint'
            )
          )
        )
      )
    );
  }

  function paintDbStatus() {
    const sys = data?.system || {};
    const outbox = sys.outbox || { pending: 0, done: 0, failed: 0 };
    dbSlot.replaceChildren(
      h(
        'div',
        { class: 'settings-db-bar' },
        h(
          'div',
          { class: 'settings-db-left' },
          icon('database', 14),
          h('strong', null, 'Baza danych:'),
          h('code', { class: 'system-code' }, sys.db_path || 'data/stok.db'),
          h('span', { class: 'section-meta' }, formatDbSize(sys.db_size_kb))
        ),
        h(
          'div',
          { class: 'chip-group' },
          badge(`Outbox: ${fmt.num(outbox.done ?? 0)} ok`, 'neutral'),
          Number(outbox.pending) > 0 && badge(`W kolejce: ${fmt.num(outbox.pending)}`, 'warn'),
          Number(outbox.failed) > 0 && badge(`Błędy: ${fmt.num(outbox.failed)}`, 'crit'),
          sys.env_file_exists ? badge('.env', 'ok') : badge('Brak .env', 'muted')
        )
      )
    );
  }

  async function saveKsef() {
    if (ksefState.saving) return;
    ksefState.saving = true;
    paintKsef();
    try {
      const payload = {
        ksef_env: ksefState.env,
        ksef_nip: ksefState.nip.trim()
      };
      if (ksefState.token.trim()) payload.ksef_token = ksefState.token.trim();
      data = await api.put('/settings', payload);
      ksefState.token = '';
      ksefState.env = data?.ksef?.env || ksefState.env;
      ksefState.nip = data?.ksef?.nip || ksefState.nip;
      paintAll();
      toast('Zapisano ustawienia KSeF 2.0', 'ok');
    } catch (err) {
      toastError(err);
    } finally {
      ksefState.saving = false;
      paintKsef();
    }
  }

  async function clearKsef() {
    try {
      data = await api.put('/settings', { clear_keys: ['ksef'] });
      ksefState.token = '';
      ksefState.testResult = null;
      paintAll();
      toast('Usunięto token KSeF');
    } catch (err) {
      toastError(err);
    }
  }

  async function testKsef() {
    if (ksefState.testing) return;
    ksefState.testing = true;
    ksefState.testResult = null;
    paintKsef();
    try {
      const res = await api.post('/ksef/test-connection', {
        env: ksefState.env,
        nip: ksefState.nip.trim() || undefined,
        token: ksefState.token.trim() || undefined
      });
      ksefState.testResult = res;
    } catch (err) {
      ksefState.testResult = { ok: false, message: err?.message || 'Błąd połączenia z KSeF' };
    } finally {
      ksefState.testing = false;
      paintKsef();
    }
  }

  function paintKsef() {
    const info = data?.ksef || {};
    const envs = [
      { id: 'test', label: 'Testowe' },
      { id: 'demo', label: 'Demo' },
      { id: 'prod', label: 'Produkcyjne' }
    ];
    const t = ksefState.testResult;
    ksefSlot.replaceChildren(
      h(
        'div',
        { class: 'settings-quick-box' },
        h(
          'div',
          { class: 'settings-ksef-head' },
          h(
            'div',
            { class: 'chip-group' },
            icon('fileText', 15),
            h('strong', { style: { fontSize: '13.5px' } }, 'KSeF 2.0 (MF)'),
            info.configured ? badge(`Połączono (${info.masked_token || 'token'})`, 'ok', 'check') : badge('Brak tokena', 'neutral')
          ),
          h(
            'div',
            { class: 'chip-group' },
            envs.map((ev) =>
              h(
                'button',
                {
                  type: 'button',
                  class: 'chip chip-xs',
                  'aria-pressed': String(ksefState.env === ev.id),
                  onclick: () => {
                    ksefState.env = ev.id;
                    paintKsef();
                  }
                },
                ev.label
              )
            )
          )
        ),
        h(
          'div',
          { class: 'form-grid' },
          field(
            'NIP sklepu (kontekst KSeF)',
            h('input', {
              type: 'text',
              class: 'input',
              placeholder: 'np. 5260250274',
              value: ksefState.nip,
              oninput: (e) => { ksefState.nip = e.target.value; }
            })
          ),
          field(
            'Token KSeF (z Aplikacji Podatnika 2.0)',
            h('input', {
              type: 'password',
              class: 'input input-secret',
              placeholder: info.has_token ? `Zapisany: ${info.masked_token}` : 'Wklej token KSeF (opcjonalnie)',
              value: ksefState.token,
              oninput: (e) => { ksefState.token = e.target.value; }
            })
          )
        ),
        h(
          'div',
          { class: 'settings-adv-foot' },
          h(
            'button',
            { type: 'button', class: 'btn btn-soft btn-sm', disabled: ksefState.testing, onclick: testKsef },
            icon('zap', 13),
            ksefState.testing ? 'Sprawdzanie...' : 'Testuj KSeF'
          ),
          t &&
            h(
              'span',
              { class: ['test-feedback', t.ok ? 'tone-ok' : 'tone-crit'] },
              icon(t.ok ? 'check' : 'alertCircle', 12),
              t.message || (t.ok ? `OK (${t.latency_ms} ms)` : 'Błąd')
            ),
          info.has_token &&
            h(
              'button',
              { type: 'button', class: 'btn btn-ghost btn-sm', onclick: clearKsef },
              icon('trash', 13),
              'Usuń token'
            ),
          h(
            'button',
            { type: 'button', class: 'btn btn-primary btn-sm', style: { marginLeft: 'auto' }, disabled: ksefState.saving, onclick: saveKsef },
            icon('check', 13),
            ksefState.saving ? 'Zapisywanie...' : 'Zapisz KSeF'
          )
        )
      )
    );
  }

  function paintAll() {
    paintMode();
    paintQuickBox();
    paintSavedKeys();
    paintKsef();
    paintAdvanced();
    paintDbStatus();
  }

  paintAll();

  const content = h('div', { class: 'settings-compact' }, modeSlot, quickSlot, savedSlot, ksefSlot, advSlot, dbSlot);

  if (inModal) {
    root.replaceChildren(content);
  } else {
    const head = h(
      'div',
      { class: 'page-head' },
      h(
        'div',
        { class: 'page-head-main' },
        h('h1', { class: 'page-title' }, 'Ustawienia'),
        h('div', { class: 'pulse-line' }, h('span', { class: 'pulse-item' }, 'Opcjonalny klucz API oraz stan lokalnej bazy'))
      )
    );
    root.replaceChildren(head, h('div', { class: 'surface' }, content));
  }
}

export default {
  id: 'ustawienia',
  label: 'Ustawienia',
  icon: 'settings',

  async render(root) {
    await mountSettingsContent(root, { inModal: false });
  }
};
