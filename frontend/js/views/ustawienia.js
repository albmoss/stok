import { h, fmt, mount } from '../dom.js';
import { icon } from '../icons.js';
import { api } from '../api.js';
import { badge, field, toast, toastError, shopNumBadge } from '../ui.js';

const PROVIDER_META = {
  gemini: { name: 'Google Gemini', keyField: 'gemini_api_key', modelField: 'gemini_model', defaultModel: 'gemini-2.5-flash' },
  anthropic: { name: 'Anthropic Claude', keyField: 'anthropic_api_key', modelField: 'anthropic_model', defaultModel: 'claude-haiku-4-5' },
  openai: { name: 'OpenAI', keyField: 'openai_api_key', modelField: 'openai_model', defaultModel: 'gpt-4o-mini' },
  custom: { name: 'Własny endpoint', keyField: 'custom_llm_api_key', modelField: 'custom_llm_model', defaultModel: 'google/gemini-2.5-flash' }
};

const MODEL_PRESETS = {
  gemini: ['gemini-2.5-flash', 'gemini-2.5-pro', 'gemini-3.5-flash-lite'],
  anthropic: ['claude-haiku-4-5', 'claude-sonnet-4-5'],
  openai: ['gpt-4o-mini', 'gpt-4.1-mini', 'gpt-4.1'],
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
      defaultModel: 'gpt-4o-mini',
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

export async function mountSettingsContent(root, { inModal = false, initialTab = 'general' } = {}) {
  const [initialSettings, initialExtApi] = await Promise.all([
    api.get('/settings'),
    api.get('/api-keys').catch(() => ({ status: { available: false, is_local: true, bind_host: '127.0.0.1', port: 8000, scopes: [] }, items: [], shops: [] }))
  ]);
  let data = initialSettings;
  let extApiData = initialExtApi;
  let activeTab = initialTab;

  const extState = {
    name: '',
    shopId: '',
    scopes: new Set(['read:stock']),
    creating: false,
    revealedKey: null,
    pingResult: null,
    pinging: false,
    busyKeyId: null
  };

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
    revealToken: false,
    saving: false,
    testing: false,
    testResult: null,
    certBusy: false,
    retryBusy: false,
    retryResult: null,
    certPassword: '',
    certFile: null,
    keyFile: null
  };

  let modeBusy = false;

  const tabsSlot = h('div');
  const generalPanel = h('div', { class: 'settings-compact' });
  const ksefPanel = h('div', { class: 'settings-compact' });
  const extApiSlot = h('div', { class: 'settings-compact' });
  const modeSlot = h('div');
  const quickSlot = h('div');
  const savedSlot = h('div');
  const ksefSlot = h('div', { class: 'settings-compact' });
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
    const advKeyWrap = h(
      'div',
      { class: 'secret-wrap' },
      keyInput,
      h(
        'button',
        {
          type: 'button',
          class: 'secret-toggle',
          'aria-label': adv.reveal ? 'Ukryj klucz' : 'Pokaż klucz',
          onclick: () => {
            adv.reveal = !adv.reveal;
            paintAdvanced();
          }
        },
        icon(adv.reveal ? 'eyeOff' : 'eye', 14)
      )
    );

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
            field('Klucz API (opcjonalnie)', advKeyWrap, true)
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

  async function generateTestOfflineCert() {
    if (ksefState.certBusy) return;
    ksefState.certBusy = true;
    paintKsef();
    try {
      await api.post('/ksef/offline-cert/generate-test', {});
      data = await api.get('/settings');
      toast('Wygenerowano testowy certyfikat KSeF Typ 2 (ECDSA)', 'ok');
    } catch (err) {
      toastError(err);
    } finally {
      ksefState.certBusy = false;
      paintKsef();
    }
  }

  async function uploadOfflineCert(certFile, keyFile) {
    if (!certFile || !keyFile || ksefState.certBusy) {
      toast('Wybierz plik certyfikatu (.pem) i klucza prywatnego (.pem)', 'crit');
      return;
    }
    ksefState.certBusy = true;
    paintKsef();
    try {
      const fd = new FormData();
      fd.append('cert_file', certFile);
      fd.append('key_file', keyFile);
      if (ksefState.certPassword) fd.append('password', ksefState.certPassword);
      await api.post('/ksef/offline-cert/upload', fd);
      ksefState.certPassword = '';
      ksefState.certFile = null;
      ksefState.keyFile = null;
      data = await api.get('/settings');
      toast('Zapisano certyfikat offline KSeF Typ 2', 'ok');
    } catch (err) {
      toastError(err);
    } finally {
      ksefState.certBusy = false;
      paintKsef();
    }
  }

  async function removeOfflineCert() {
    if (ksefState.certBusy) return;
    ksefState.certBusy = true;
    paintKsef();
    try {
      await api.del('/ksef/offline-cert');
      data = await api.get('/settings');
      toast('Usunięto certyfikat offline Typ 2');
    } catch (err) {
      toastError(err);
    } finally {
      ksefState.certBusy = false;
      paintKsef();
    }
  }

  async function retryOfflineKsef() {
    if (ksefState.retryBusy) return;
    ksefState.retryBusy = true;
    ksefState.retryResult = null;
    paintKsef();
    try {
      const res = await api.post('/ksef/retry-offline', {});
      ksefState.retryResult = res;
      data = await api.get('/settings');
    } catch (err) {
      ksefState.retryResult = { error: err?.message || 'Błąd dosyłania' };
    } finally {
      ksefState.retryBusy = false;
      paintKsef();
    }
  }

  function filePickControl(label, file, accept, onPick) {
    const input = h('input', {
      type: 'file',
      accept,
      hidden: true,
      onchange: (e) => {
        const picked = e.target.files?.[0] || null;
        onPick(picked);
      }
    });
    return h(
      'div',
      { class: 'field' },
      h('span', { class: 'field-label' }, label),
      input,
      h(
        'button',
        {
          type: 'button',
          class: ['file-pick-btn', file && 'has-file'],
          onclick: () => input.click()
        },
        icon(file ? 'check' : 'upload', 15),
        h('span', { class: 'file-pick-name' }, file ? file.name : 'Wybierz plik...'),
        h('span', { class: 'file-pick-ext' }, accept.replace(/\./g, '').toUpperCase().split(',')[0])
      )
    );
  }

  function paintKsef() {
    const info = data?.ksef || {};
    const cert = info.offline_cert || {};
    const pendingCount = Number(info.offline_pending_count || 0);
    const envs = [
      { id: 'test', label: 'Testowe' },
      { id: 'demo', label: 'Demo' },
      { id: 'prod', label: 'Produkcyjne' }
    ];
    const t = ksefState.testResult;

    const ksefConnCard = h(
      'section',
      { class: 'settings-card' },
      h(
        'div',
        { class: 'settings-card-head' },
        h(
          'div',
          { class: 'settings-card-title' },
          h('span', { class: 'settings-card-ic' }, icon('fileText', 16)),
          h('strong', null, 'Połączenie z KSeF 2.0'),
          info.configured ? badge(`Połączono · ${info.masked_token || 'token'}`, 'ok', 'check') : badge('Brak tokena', 'neutral')
        ),
        h(
          'div',
          { class: 'seg-control' },
          envs.map((ev) =>
            h(
              'button',
              {
                type: 'button',
                class: ['seg-btn', ksefState.env === ev.id && 'is-active'],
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
        { class: 'form-grid settings-form-grid' },
        field(
          'NIP sklepu',
          h('input', {
            type: 'text',
            class: 'input',
            placeholder: 'np. 5260250274',
            value: ksefState.nip,
            oninput: (e) => { ksefState.nip = e.target.value; }
          })
        ),
        field(
          'Token KSeF (Aplikacja Podatnika 2.0)',
          h(
            'div',
            { class: 'secret-wrap' },
            h('input', {
              type: ksefState.revealToken ? 'text' : 'password',
              class: 'input input-secret',
              placeholder: info.has_token ? `Zapisany: ${info.masked_token}` : 'Wklej token (opcjonalnie)',
              value: ksefState.token,
              oninput: (e) => { ksefState.token = e.target.value; }
            }),
            h(
              'button',
              {
                type: 'button',
                class: 'secret-toggle',
                'aria-label': ksefState.revealToken ? 'Ukryj token' : 'Pokaż token',
                onclick: () => {
                  ksefState.revealToken = !ksefState.revealToken;
                  paintKsef();
                }
              },
              icon(ksefState.revealToken ? 'eyeOff' : 'eye', 14)
            )
          )
        )
      ),
      t &&
        h(
          'div',
          { class: ['settings-notice', t.ok ? 'is-ok' : 'is-crit'] },
          icon(t.ok ? 'check' : 'alertCircle', 14),
          h('span', null, t.message || (t.ok ? `OK (${t.latency_ms} ms)` : 'Błąd połączenia'))
        ),
      h(
        'div',
        { class: 'settings-card-foot' },
        h(
          'button',
          { type: 'button', class: 'btn btn-soft btn-sm', disabled: ksefState.testing, onclick: testKsef },
          icon('zap', 14),
          ksefState.testing ? 'Sprawdzanie...' : 'Testuj połączenie'
        ),
        info.has_token &&
          h(
            'button',
            { type: 'button', class: 'btn btn-ghost btn-sm', onclick: clearKsef },
            icon('trash', 14),
            'Usuń token'
          ),
        h(
          'button',
          { type: 'button', class: 'btn btn-primary btn-sm', style: { marginLeft: 'auto' }, disabled: ksefState.saving, onclick: saveKsef },
          icon('check', 14),
          ksefState.saving ? 'Zapisywanie...' : 'Zapisz KSeF'
        )
      )
    );

    const offlineCertCard = h(
      'section',
      { class: 'settings-card' },
      h(
        'div',
        { class: 'settings-card-head' },
        h(
          'div',
          { class: 'settings-card-title' },
          h('span', { class: 'settings-card-ic' }, icon('shield', 16)),
          h('strong', null, 'Certyfikat offline (Typ 2)'),
          cert.configured
            ? badge(`${cert.algorithm || 'PEM'} · do ${cert.valid_until || ''}`, 'ok', 'check')
            : badge('Brak (tylko QR I)', 'neutral')
        ),
        badge(
          pendingCount > 0 ? `Kolejka offline24: ${pendingCount}` : 'Kolejka offline24: 0',
          pendingCount > 0 ? 'warn' : 'neutral',
          'clock'
        )
      ),
      cert.configured &&
        h(
          'div',
          { class: 'ext-api-banner-tags' },
          h('span', { class: 'line-row-sub' }, 'Nr seryjny:'),
          h('code', { class: 'ext-api-code' }, cert.serial || '')
        ),
      h(
        'div',
        { class: 'form-grid settings-form-grid' },
        filePickControl('Certyfikat Typ 2 (.pem)', ksefState.certFile, '.pem,.crt,.cer', (f) => {
          ksefState.certFile = f;
          paintKsef();
        }),
        filePickControl('Klucz prywatny (.pem)', ksefState.keyFile, '.pem,.key', (f) => {
          ksefState.keyFile = f;
          paintKsef();
        })
      ),
      ksefState.retryResult &&
        h(
          'div',
          { class: ['settings-notice', ksefState.retryResult.error ? 'is-warn' : 'is-ok'] },
          icon(ksefState.retryResult.error ? 'alertCircle' : 'check', 14),
          h('span', null, ksefState.retryResult.error || `Wysłano: ${ksefState.retryResult.sent || 0} · Pozostało offline: ${ksefState.retryResult.still_offline || 0}`)
        ),
      h(
        'div',
        { class: 'settings-card-foot' },
        h(
          'button',
          {
            type: 'button',
            class: 'btn btn-soft btn-sm',
            disabled: ksefState.certBusy || !ksefState.certFile || !ksefState.keyFile,
            onclick: () => uploadOfflineCert(ksefState.certFile, ksefState.keyFile)
          },
          icon('upload', 14),
          'Wgraj PEM'
        ),
        h(
          'button',
          {
            type: 'button',
            class: 'btn btn-soft btn-sm',
            disabled: ksefState.certBusy,
            onclick: generateTestOfflineCert
          },
          icon('wand', 14),
          'Generuj testowy (ECDSA)'
        ),
        cert.configured &&
          h(
            'button',
            { type: 'button', class: 'btn btn-ghost btn-sm', disabled: ksefState.certBusy, onclick: removeOfflineCert },
            icon('trash', 14),
            'Usuń'
          ),
        h(
          'button',
          {
            type: 'button',
            class: 'btn btn-primary btn-sm',
            style: { marginLeft: 'auto' },
            disabled: ksefState.retryBusy || pendingCount === 0,
            onclick: retryOfflineKsef
          },
          icon('refresh', 14),
          ksefState.retryBusy ? 'Dosyłanie...' : `Dosyłaj zaległe (${pendingCount})`
        )
      )
    );

    const resilienceStrip = h(
      'div',
      { class: 'settings-resilience-row' },
      badge('SQLite WAL + FULL (prąd)', 'ok', 'database'),
      badge('Auto-kopia bazy', 'neutral', 'check'),
      badge('Deduplikacja POS', 'neutral', 'monitor'),
      badge('Auto-fallback offline24', 'neutral', 'shield')
    );

    ksefSlot.replaceChildren(ksefConnCard, offlineCertCard, resilienceStrip);
  }

  const SCOPE_LABELS = {
    'read:stock': 'Magazyn',
    'read:sales': 'Sprzedaż',
    'read:orders': 'Zamówienia',
    'read:invoices': 'Faktury',
    'read:suppliers': 'Dostawcy',
    'write:pos': 'Kasa POS (zapis)'
  };

  async function refreshExtApi() {
    extApiData = await api.get('/api-keys');
    paintTabs();
    paintExtApi();
  }

  async function copyText(text, okMsg = 'Skopiowano') {
    try {
      await navigator.clipboard.writeText(text);
      toast(okMsg, 'ok');
    } catch {
      toast('Zaznacz i skopiuj ręcznie', 'warn');
    }
  }

  async function createExtKey() {
    const cleanName = extState.name.trim();
    if (!cleanName) {
      toast('Wpisz nazwę klucza API', 'crit');
      return;
    }
    if (!extState.scopes.size) {
      toast('Wybierz co najmniej jedno uprawnienie', 'crit');
      return;
    }
    extState.creating = true;
    paintExtApi();
    try {
      const res = await api.post('/api-keys', {
        name: cleanName,
        scopes: [...extState.scopes],
        shop_id: extState.shopId ? Number(extState.shopId) : null
      });
      extState.name = '';
      extState.revealedKey = {
        name: res?.item?.name || cleanName,
        secret: res?.secret_key || ''
      };
      await refreshExtApi();
      toast('Wygenerowano klucz API', 'ok');
    } catch (err) {
      toastError(err);
    } finally {
      extState.creating = false;
      paintExtApi();
    }
  }

  async function revokeExtKey(keyId) {
    extState.busyKeyId = keyId;
    paintExtApi();
    try {
      await api.post(`/api-keys/${keyId}/revoke`, {});
      await refreshExtApi();
      toast('Unieważniono klucz API');
    } catch (err) {
      toastError(err);
    } finally {
      extState.busyKeyId = null;
      paintExtApi();
    }
  }

  async function deleteExtKey(keyId) {
    extState.busyKeyId = keyId;
    paintExtApi();
    try {
      await api.del(`/api-keys/${keyId}`);
      await refreshExtApi();
      toast('Usunięto klucz API');
    } catch (err) {
      toastError(err);
    } finally {
      extState.busyKeyId = null;
      paintExtApi();
    }
  }

  async function testExtPing() {
    extState.pinging = true;
    extState.pingResult = null;
    paintExtApi();
    try {
      const headers = {};
      if (extState.revealedKey?.secret) {
        headers.Authorization = `Bearer ${extState.revealedKey.secret}`;
      }
      const res = await fetch('/api/v1/ping', { headers });
      const body = await res.json().catch(() => ({}));
      extState.pingResult = {
        status: res.status,
        ok: res.ok,
        detail: res.ok
          ? `200 OK · ${body.key_name || 'połączono'}`
          : `${res.status} · ${body.detail || res.statusText}`
      };
    } catch (err) {
      extState.pingResult = { status: 0, ok: false, detail: err?.message || 'Błąd połączenia' };
    } finally {
      extState.pinging = false;
      paintExtApi();
    }
  }

  function paintExtApi() {
    const status = extApiData?.status || {};
    const items = extApiData?.items || [];
    const shops = extApiData?.shops || [];
    const scopesList = status.scopes?.length
      ? status.scopes
      : Object.entries(SCOPE_LABELS).map(([id, label]) => ({ id, label, method: id.startsWith('write') ? 'POST' : 'GET', path: `/api/v1/${id.split(':')[1]}` }));
    const available = Boolean(status.available);
    const addr = `${status.bind_host || '127.0.0.1'}:${status.port || 8000}`;

    const statusBanner = h(
      'div',
      { class: ['ext-api-banner', available ? 'is-open' : 'is-locked'] },
      h(
        'div',
        { class: 'ext-api-banner-ic' },
        icon(available ? 'globe' : 'lock', 18)
      ),
      h(
        'div',
        { class: 'ext-api-banner-main' },
        h(
          'div',
          { class: 'ext-api-banner-title-row' },
          h('strong', null, available ? 'API zewnętrzne aktywne' : 'Dostęp zewnętrzny zablokowany'),
          badge(available ? `Sieć: ${addr}` : `Lokalnie: ${addr}`, available ? 'ok' : 'warn', available ? 'check' : 'lock')
        ),
        h(
          'div',
          { class: 'ext-api-banner-tags' },
          !available && h('span', { class: 'ext-api-env-tag' }, 'Wymaga wystawienia:'),
          !available && h('code', { class: 'ext-api-code' }, 'STOK_HOST=0.0.0.0'),
          !available && h('span', { class: 'ext-api-env-tag' }, 'lub'),
          !available && h('code', { class: 'ext-api-code' }, 'STOK_EXTERNAL_API_ENABLED=1'),
          available && h('code', { class: 'ext-api-code' }, `${status.base_url || '/api/v1'}`),
          h(
            'a',
            { class: 'ext-api-docs-link', href: '/docs', target: '_blank', rel: 'noopener' },
            icon('externalLink', 12),
            'Swagger /docs'
          )
        )
      )
    );

    const revealedBox = extState.revealedKey?.secret
      ? h(
          'div',
          { class: 'ext-api-reveal' },
          h(
            'div',
            { class: 'ext-api-reveal-head' },
            h('strong', null, `Nowy klucz: ${extState.revealedKey.name}`),
            badge('Zapisz teraz, pokaże się raz', 'warn', 'key')
          ),
          h('code', { class: 'ext-api-secret' }, extState.revealedKey.secret),
          h(
            'div',
            { class: 'chip-group' },
            h(
              'button',
              {
                type: 'button',
                class: 'btn btn-primary btn-sm',
                onclick: () => copyText(extState.revealedKey.secret, 'Skopiowano klucz API')
              },
              icon('copy', 13),
              'Kopiuj klucz'
            ),
            h(
              'button',
              {
                type: 'button',
                class: 'btn btn-soft btn-sm',
                onclick: () => copyText(`curl -H "Authorization: Bearer ${extState.revealedKey.secret}" http://${addr}/api/v1/products`, 'Skopiowano komendę curl')
              },
              icon('code', 13),
              'Kopiuj curl'
            ),
            h(
              'button',
              {
                type: 'button',
                class: 'btn btn-ghost btn-sm',
                style: { marginLeft: 'auto' },
                onclick: () => {
                  extState.revealedKey = null;
                  paintExtApi();
                }
              },
              'Gotowe'
            )
          )
        )
      : null;

    const createBox = h(
      'section',
      { class: 'settings-card' },
      h(
        'div',
        { class: 'settings-card-head' },
        h(
          'div',
          { class: 'settings-card-title' },
          h('span', { class: 'settings-card-ic' }, icon('key', 16)),
          h('strong', null, 'Nowy klucz dostępu')
        ),
        badge(`${extState.scopes.size} ${fmt.plural(extState.scopes.size, 'uprawnienie', 'uprawnienia', 'uprawnień')}`, 'neutral')
      ),
      h(
        'div',
        { class: 'form-grid settings-form-grid' },
        field(
          'Nazwa integracji',
          h('input', {
            type: 'text',
            class: 'input',
            placeholder: 'np. Księgowość, Sklep WWW, Raporty BI',
            value: extState.name,
            oninput: (e) => { extState.name = e.target.value; },
            onkeydown: (e) => {
              if (e.key === 'Enter') {
                e.preventDefault();
                createExtKey();
              }
            }
          })
        ),
        field(
          'Zakres sklepów',
          h(
            'select',
            {
              class: 'select',
              value: extState.shopId,
              onchange: (e) => { extState.shopId = e.target.value; }
            },
            h('option', { value: '' }, 'Wszystkie sklepy'),
            shops.map((s, idx) => h('option', { value: String(s.id), selected: String(s.id) === String(extState.shopId) }, `#${idx + 1} ${s.name}`))
          )
        )
      ),
      h(
        'div',
        { class: 'field' },
        h('span', { class: 'field-label' }, 'Uprawnienia'),
        h(
          'div',
          { class: 'chip-group' },
          scopesList.map((sc) => {
            const on = extState.scopes.has(sc.id);
            return h(
              'button',
              {
                type: 'button',
                class: 'chip chip-xs',
                'aria-pressed': String(on),
                title: `${sc.method} ${sc.path}`,
                onclick: () => {
                  if (on) extState.scopes.delete(sc.id);
                  else extState.scopes.add(sc.id);
                  paintExtApi();
                }
              },
              on && icon('check', 12),
              SCOPE_LABELS[sc.id] || sc.label
            );
          })
        )
      ),
      extState.pingResult &&
        h(
          'div',
          { class: ['settings-notice', extState.pingResult.ok ? 'is-ok' : 'is-warn'] },
          icon(extState.pingResult.ok ? 'check' : 'lock', 14),
          h('span', null, extState.pingResult.detail)
        ),
      h(
        'div',
        { class: 'settings-card-foot' },
        h(
          'button',
          { type: 'button', class: 'btn btn-soft btn-sm', disabled: extState.pinging, onclick: testExtPing },
          icon('zap', 14),
          extState.pinging ? 'Sprawdzanie...' : 'Sprawdź /api/v1/ping'
        ),
        h(
          'button',
          {
            type: 'button',
            class: 'btn btn-primary btn-sm',
            style: { marginLeft: 'auto' },
            disabled: extState.creating,
            onclick: createExtKey
          },
          icon('plus', 14),
          extState.creating ? 'Tworzenie...' : 'Wygeneruj klucz'
        )
      )
    );

    const keysList = h(
      'section',
      { class: 'settings-card' },
      h(
        'div',
        { class: 'settings-card-head' },
        h(
          'div',
          { class: 'settings-card-title' },
          h('strong', null, `Aktywne klucze (${items.length})`)
        ),
        h('span', { class: 'line-row-sub' }, 'Authorization: Bearer lub X-API-Key')
      ),
      !items.length
        ? h('div', { class: 'ext-api-empty' }, 'Brak wygenerowanych kluczy API')
        : h(
            'div',
            { class: 'ext-api-rows' },
            items.map((k) => {
              const busy = extState.busyKeyId === k.id;
              return h(
                'div',
                { class: ['ext-api-row', !k.active && 'is-revoked'] },
                h(
                  'div',
                  { class: 'ext-api-row-main' },
                  h(
                    'div',
                    { class: 'ext-api-row-top' },
                    h('strong', null, k.name),
                    k.shop_id ? shopNumBadge(k.shop_id, { compact: true }) : badge('Wszystkie', 'neutral'),
                    h('code', { class: 'ext-api-prefix' }, `${k.key_prefix}...`),
                    badge(k.active ? 'Aktywny' : 'Unieważniony', k.active ? 'ok' : 'neutral')
                  ),
                  h(
                    'div',
                    { class: 'ext-api-row-scopes' },
                    (k.scopes || []).map((sc) => h('span', { class: 'ext-api-scope-tag' }, SCOPE_LABELS[sc] || sc)),
                    h('span', { class: 'line-row-sub' }, `${fmt.num(k.request_count || 0)} zapytań`)
                  )
                ),
                h(
                  'div',
                  { class: 'chip-group' },
                  k.active &&
                    h(
                      'button',
                      { type: 'button', class: 'btn btn-soft btn-sm', disabled: busy, onclick: () => revokeExtKey(k.id) },
                      'Unieważnij'
                    ),
                  h(
                    'button',
                    {
                      type: 'button',
                      class: 'btn btn-ghost btn-icon',
                      title: 'Usuń klucz',
                      'aria-label': 'Usuń klucz',
                      disabled: busy,
                      onclick: () => deleteExtKey(k.id)
                    },
                    icon('trash', 14)
                  )
                )
              );
            })
          )
    );

    const endpointsList = status.endpoints?.length ? status.endpoints : scopesList;
    const endpointsStrip = h(
      'details',
      { class: 'settings-advanced' },
      h(
        'summary',
        { class: 'settings-advanced-sum' },
        icon('code', 14),
        h('span', null, `Dostępne endpointy (/api/v1 · ${endpointsList.length})`),
        icon('chevronDown', 14)
      ),
      h(
        'div',
        { class: 'settings-advanced-body' },
        h(
          'div',
          { class: 'ext-api-endpoints' },
          endpointsList.map((sc) =>
            h(
              'div',
              { class: 'ext-api-ep' },
              h('span', { class: ['ext-api-method', sc.method === 'POST' && 'is-post'] }, sc.method),
              h('code', null, sc.path),
              h('span', { class: 'ext-api-ep-scope' }, sc.id)
            )
          )
        )
      )
    );

    mount(extApiSlot, statusBanner, revealedBox, createBox, keysList, endpointsStrip);
  }

  function paintTabs() {
    const extAvail = Boolean(extApiData?.status?.available);
    const tabs = [
      { id: 'general', label: 'Ogólne i AI', ic: 'settings' },
      { id: 'ksef', label: 'KSeF 2.0', ic: 'fileText' },
      { id: 'api', label: 'API zewnętrzne', ic: extAvail ? 'globe' : 'lock' }
    ];
    tabsSlot.replaceChildren(
      h(
        'div',
        { class: 'settings-tabs', role: 'tablist' },
        tabs.map((t) =>
          h(
            'button',
            {
              type: 'button',
              role: 'tab',
              class: ['settings-tab', activeTab === t.id && 'is-active'],
              'aria-selected': String(activeTab === t.id),
              onclick: () => {
                activeTab = t.id;
                paintTabs();
                syncTabVisibility();
              }
            },
            icon(t.ic, 14),
            t.label
          )
        )
      )
    );
  }

  function syncTabVisibility() {
    generalPanel.hidden = activeTab !== 'general';
    ksefPanel.hidden = activeTab !== 'ksef';
    extApiSlot.hidden = activeTab !== 'api';
  }

  function paintAll() {
    paintTabs();
    paintMode();
    paintQuickBox();
    paintSavedKeys();
    paintKsef();
    paintAdvanced();
    paintDbStatus();
    paintExtApi();
    syncTabVisibility();
  }

  generalPanel.replaceChildren(modeSlot, quickSlot, savedSlot, advSlot, dbSlot);
  ksefPanel.replaceChildren(ksefSlot);
  paintAll();

  const content = h('div', { class: 'settings-compact' }, tabsSlot, generalPanel, ksefPanel, extApiSlot);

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
