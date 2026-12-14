import { h, fmt } from '../dom.js';
import { icon } from '../icons.js';
import { api } from '../api.js';
import { badge, field, toast, toastError } from '../ui.js';

const PROVIDER_OPTIONS = [
  { id: 'none', label: 'Wyłączony (bez klucza)' },
  { id: 'auto', label: 'Automatyczny' },
  { id: 'gemini', label: 'Google Gemini' },
  { id: 'anthropic', label: 'Anthropic Claude' },
  { id: 'openai', label: 'OpenAI' },
  { id: 'custom', label: 'Własny endpoint (OpenRouter, xAI, Groq, Ollama)' }
];

const ACTIVE_LABELS = {
  gemini: 'Gemini',
  anthropic: 'Anthropic',
  openai: 'OpenAI',
  custom: 'Własny'
};

const PROVIDER_DEFS = [
  {
    id: 'gemini',
    name: 'Google Gemini',
    keyField: 'gemini_api_key',
    modelField: 'gemini_model',
    keyPlaceholder: 'AIza...',
    defaultModel: 'gemini-2.5-flash',
    presets: ['gemini-2.5-flash', 'gemini-2.5-pro', 'gemini-3.5-flash-lite', 'gemini-3.8-flash']
  },
  {
    id: 'anthropic',
    name: 'Anthropic Claude',
    keyField: 'anthropic_api_key',
    modelField: 'anthropic_model',
    keyPlaceholder: 'sk-ant-...',
    defaultModel: 'claude-haiku-4-5',
    presets: ['claude-haiku-4-5', 'claude-sonnet-4-5', 'claude-haiku-5-5', 'claude-sonnet-5-5']
  },
  {
    id: 'openai',
    name: 'OpenAI',
    keyField: 'openai_api_key',
    modelField: 'openai_model',
    keyPlaceholder: 'sk-...',
    defaultModel: 'gpt-6-luna',
    presets: ['gpt-6-luna', 'gpt-4o-mini', 'gpt-4.1-mini', 'gpt-4.1']
  }
];

const CUSTOM_PRESETS = [
  { label: 'OpenRouter', baseUrl: 'https://openrouter.ai/api/v1', model: 'google/gemini-2.5-flash' },
  { label: 'xAI / Grok', baseUrl: 'https://api.x.ai/v1', model: 'grok-2-vision-1212' },
  { label: 'Groq', baseUrl: 'https://api.groq.com/openai/v1', model: 'meta-llama/llama-4-scout-17b-16e-instruct' },
  { label: 'DeepSeek', baseUrl: 'https://api.deepseek.com/v1', model: 'deepseek-chat' },
  { label: 'Ollama lokalnie', baseUrl: 'http://localhost:11434/v1', model: 'llama3.2-vision' }
];

const CUSTOM_MODEL_PRESETS = [
  'google/gemini-2.5-flash',
  'anthropic/claude-haiku-4-5',
  'grok-2-vision-1212',
  'meta-llama/llama-4-scout-17b-16e-instruct',
  'deepseek-chat',
  'llama3.2-vision'
];

function formatDbSize(sizeKb) {
  const kb = Number(sizeKb) || 0;
  if (kb >= 1024) return `${(kb / 1024).toFixed(2)} MB (${fmt.num(kb)} KB)`;
  return `${fmt.num(kb)} KB`;
}

export default {
  id: 'ustawienia',
  label: 'Ustawienia',
  icon: 'settings',

  async render(root) {
    let data = await api.get('/settings');

    const draft = {
      llm_provider: data?.llm_provider || 'none',
      gemini_api_key: '',
      gemini_model: data?.providers?.gemini?.model || 'gemini-2.5-flash',
      anthropic_api_key: '',
      anthropic_model: data?.providers?.anthropic?.model || 'claude-haiku-4-5',
      openai_api_key: '',
      openai_model: data?.providers?.openai?.model || 'gpt-6-luna',
      custom_llm_api_key: '',
      custom_llm_base_url: data?.providers?.custom?.base_url || 'https://openrouter.ai/api/v1',
      custom_llm_model: data?.providers?.custom?.model || ''
    };

    const reveal = {
      gemini: false,
      anthropic: false,
      openai: false,
      custom: false
    };

    const testState = {
      gemini: null,
      anthropic: null,
      openai: null,
      custom: null
    };

    let saving = false;
    let dirty = false;

    const statusSlot = h('div');
    const selectorSlot = h('div');
    const cardsSlot = h('div');
    const saveBarSlot = h('div');
    const systemSlot = h('div');

    function syncDraftFromServer(res) {
      data = res;
      draft.llm_provider = res?.llm_provider || 'none';
      draft.gemini_api_key = '';
      draft.gemini_model = res?.providers?.gemini?.model || 'gemini-2.5-flash';
      draft.anthropic_api_key = '';
      draft.anthropic_model = res?.providers?.anthropic?.model || 'claude-haiku-4-5';
      draft.openai_api_key = '';
      draft.openai_model = res?.providers?.openai?.model || 'gpt-6-luna';
      draft.custom_llm_api_key = '';
      draft.custom_llm_base_url = res?.providers?.custom?.base_url || 'https://openrouter.ai/api/v1';
      draft.custom_llm_model = res?.providers?.custom?.model || '';
      dirty = false;
    }

    function buildPayload() {
      const payload = {
        llm_provider: draft.llm_provider,
        gemini_model: draft.gemini_model.trim(),
        anthropic_model: draft.anthropic_model.trim(),
        openai_model: draft.openai_model.trim(),
        custom_llm_base_url: draft.custom_llm_base_url.trim(),
        custom_llm_model: draft.custom_llm_model.trim()
      };
      if (draft.gemini_api_key.trim()) payload.gemini_api_key = draft.gemini_api_key.trim();
      if (draft.anthropic_api_key.trim()) payload.anthropic_api_key = draft.anthropic_api_key.trim();
      if (draft.openai_api_key.trim()) payload.openai_api_key = draft.openai_api_key.trim();
      if (draft.custom_llm_api_key.trim()) payload.custom_llm_api_key = draft.custom_llm_api_key.trim();
      return payload;
    }

    function buildProviderPayload(providerId) {
      if (providerId === 'gemini') {
        const p = { gemini_model: draft.gemini_model.trim() };
        if (draft.gemini_api_key.trim()) p.gemini_api_key = draft.gemini_api_key.trim();
        return p;
      }
      if (providerId === 'anthropic') {
        const p = { anthropic_model: draft.anthropic_model.trim() };
        if (draft.anthropic_api_key.trim()) p.anthropic_api_key = draft.anthropic_api_key.trim();
        return p;
      }
      if (providerId === 'openai') {
        const p = { openai_model: draft.openai_model.trim() };
        if (draft.openai_api_key.trim()) p.openai_api_key = draft.openai_api_key.trim();
        return p;
      }
      const p = {
        custom_llm_base_url: draft.custom_llm_base_url.trim(),
        custom_llm_model: draft.custom_llm_model.trim()
      };
      if (draft.custom_llm_api_key.trim()) p.custom_llm_api_key = draft.custom_llm_api_key.trim();
      return p;
    }

    async function saveAll() {
      if (saving) return;
      saving = true;
      paintSaveBar();
      try {
        const res = await api.put('/settings', buildPayload());
        syncDraftFromServer(res);
        paintAll();
        toast('Zapisano ustawienia', 'ok');
      } catch (err) {
        toastError(err);
      } finally {
        saving = false;
        paintSaveBar();
      }
    }

    async function clearKey(providerId) {
      try {
        const res = await api.put('/settings', { clear_keys: [providerId] });
        data = res;
        if (providerId === 'gemini') draft.gemini_api_key = '';
        else if (providerId === 'anthropic') draft.anthropic_api_key = '';
        else if (providerId === 'openai') draft.openai_api_key = '';
        else if (providerId === 'custom') draft.custom_llm_api_key = '';
        testState[providerId] = null;
        paintAll();
        toast('Usunięto klucz API');
      } catch (err) {
        toastError(err);
      }
    }

    async function testProvider(providerId) {
      testState[providerId] = { loading: true };
      paintCards();
      try {
        const pendingPatch = buildProviderPayload(providerId);
        const serverProv = data?.providers?.[providerId] || {};
        const hasPendingKey =
          (providerId === 'gemini' && draft.gemini_api_key.trim()) ||
          (providerId === 'anthropic' && draft.anthropic_api_key.trim()) ||
          (providerId === 'openai' && draft.openai_api_key.trim()) ||
          (providerId === 'custom' && draft.custom_llm_api_key.trim());
        const hasModelDiff =
          (providerId === 'gemini' && draft.gemini_model.trim() !== (serverProv.model || '')) ||
          (providerId === 'anthropic' && draft.anthropic_model.trim() !== (serverProv.model || '')) ||
          (providerId === 'openai' && draft.openai_model.trim() !== (serverProv.model || '')) ||
          (providerId === 'custom' && (draft.custom_llm_model.trim() !== (serverProv.model || '') || draft.custom_llm_base_url.trim() !== (serverProv.base_url || '')));

        if (hasPendingKey || hasModelDiff) {
          const updated = await api.put('/settings', pendingPatch);
          data = updated;
          if (providerId === 'gemini') draft.gemini_api_key = '';
          else if (providerId === 'anthropic') draft.anthropic_api_key = '';
          else if (providerId === 'openai') draft.openai_api_key = '';
          else if (providerId === 'custom') draft.custom_llm_api_key = '';
        }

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
          message: err?.message || 'Błąd połączenia z dostawcą'
        };
      }
      paintStatus();
      paintCards();
      paintSystem();
    }

    function renderTestFeedback(providerId) {
      const t = testState[providerId];
      if (!t) return null;
      if (t.loading) {
        return h('span', { class: 'test-feedback tone-neutral' }, 'Sprawdzanie połączenia...');
      }
      if (t.ok) {
        const parts = ['OK'];
        if (t.latency_ms != null) parts.push(`${fmt.num(t.latency_ms)} ms`);
        if (t.model) parts.push(t.model);
        return h('span', { class: 'test-feedback tone-ok' }, icon('check', 13), parts.join(' · '));
      }
      return h('span', { class: 'test-feedback tone-crit' }, icon('alert', 13), t.message || 'Błąd testu');
    }

    function renderMaskedRow(providerId, info) {
      if (!info?.configured) return null;
      return h(
        'div',
        { class: 'masked-key-row' },
        h('span', { class: 'masked-key-chip' }, icon('key', 12), info.masked_key || 'Zapisany klucz'),
        h(
          'button',
          {
            type: 'button',
            class: 'btn btn-ghost btn-sm',
            onclick: () => clearKey(providerId)
          },
          icon('trash', 13),
          'Usuń klucz'
        )
      );
    }

    function renderPasswordField(providerId, keyField, placeholder, isConfigured) {
      const shown = reveal[providerId];
      const inp = h('input', {
        type: shown ? 'text' : 'password',
        class: 'input input-secret',
        autocomplete: 'off',
        spellcheck: 'false',
        placeholder: isConfigured ? 'Wpisz nowy klucz, aby nadpisać' : placeholder,
        value: draft[keyField],
        oninput: (e) => {
          draft[keyField] = e.target.value;
          dirty = true;
          paintSaveBar();
        }
      });
      return h(
        'div',
        { class: 'secret-wrap' },
        inp,
        h(
          'button',
          {
            type: 'button',
            class: 'secret-toggle',
            title: shown ? 'Ukryj klucz' : 'Pokaż klucz',
            'aria-label': shown ? 'Ukryj klucz' : 'Pokaż klucz',
            onclick: () => {
              reveal[providerId] = !reveal[providerId];
              inp.type = reveal[providerId] ? 'text' : 'password';
              paintCards();
            }
          },
          icon(shown ? 'eyeOff' : 'eye', 15)
        )
      );
    }

    function paintStatus() {
      const keyless = Boolean(data?.keyless_mode) || !data?.active_provider || data.active_provider === 'none';
      const activeLabel = ACTIVE_LABELS[data?.active_provider] || data?.active_provider || '';
      const configuredCount = Object.values(data?.providers || {}).filter((p) => p?.configured).length;

      statusSlot.replaceChildren(
        h(
          'div',
          { class: 'settings-status-strip' },
          h(
            'div',
            { class: 'chip-group' },
            keyless
              ? badge('Tryb lokalny (bez klucza)', 'ok', 'check')
              : badge(`Aktywny: ${activeLabel}`, 'accent', 'zap'),
            !keyless && data?.active_model && badge(data.active_model, 'neutral'),
            configuredCount > 0 && badge(`Zapisane klucze: ${configuredCount}`, 'neutral', 'key')
          ),
          h('span', { class: 'section-meta' }, 'Opcjonalny odczyt zdjęć dokumentów i weryfikacja kategorii')
        )
      );
    }

    function paintSelector() {
      selectorSlot.replaceChildren(
        h(
          'section',
          { class: 'surface settings-section' },
          h(
            'div',
            { class: 'section-head' },
            h('h2', { class: 'section-title' }, icon('plug', 17), 'Aktywny dostawca (opcjonalnie)'),
            h('span', { class: 'section-meta' }, 'Aplikacja działa w pełni bez klucza')
          ),
          h(
            'div',
            { class: 'chip-group', role: 'radiogroup', 'aria-label': 'Aktywny dostawca' },
            PROVIDER_OPTIONS.map((opt) =>
              h(
                'button',
                {
                  type: 'button',
                  role: 'radio',
                  class: 'chip',
                  'aria-checked': String(draft.llm_provider === opt.id),
                  'aria-pressed': String(draft.llm_provider === opt.id),
                  onclick: () => {
                    draft.llm_provider = opt.id;
                    dirty = true;
                    paintSelector();
                    paintSaveBar();
                  }
                },
                opt.label
              )
            )
          )
        )
      );
    }

    function paintCards() {
      const providers = data?.providers || {};
      const activeProv = data?.active_provider || 'none';

      const standardCards = PROVIDER_DEFS.map((def) => {
        const info = providers[def.id] || {};
        const listId = `models-list-${def.id}`;
        const isActive = activeProv === def.id;
        const testing = Boolean(testState[def.id]?.loading);

        return h(
          'article',
          { class: ['provider-card', isActive && 'is-active'] },
          h(
            'div',
            { class: 'provider-card-head' },
            h(
              'div',
              { class: 'provider-card-title-row' },
              h('h3', { class: 'provider-card-title' }, def.name),
              isActive && badge('Aktywny', 'accent')
            ),
            info.configured ? badge('Skonfigurowany', 'ok') : badge('Brak klucza', 'muted')
          ),
          renderMaskedRow(def.id, info),
          field('Klucz API', renderPasswordField(def.id, def.keyField, def.keyPlaceholder, Boolean(info.configured))),
          h('datalist', { id: listId }, def.presets.map((m) => h('option', { value: m }))),
          field(
            'Model',
            h('input', {
              type: 'text',
              class: 'input',
              list: listId,
              placeholder: def.defaultModel,
              value: draft[def.modelField],
              oninput: (e) => {
                draft[def.modelField] = e.target.value;
                dirty = true;
                paintSaveBar();
              }
            })
          ),
          h(
            'div',
            { class: 'provider-card-foot' },
            h(
              'button',
              {
                type: 'button',
                class: 'btn btn-soft btn-sm',
                disabled: testing,
                onclick: () => testProvider(def.id)
              },
              icon('zap', 13),
              testing ? 'Testowanie...' : 'Testuj'
            ),
            renderTestFeedback(def.id)
          )
        );
      });

      const customInfo = providers.custom || {};
      const customActive = activeProv === 'custom';
      const customTesting = Boolean(testState.custom?.loading);
      const customListId = 'models-list-custom';

      const baseUrlInput = h('input', {
        type: 'url',
        class: 'input',
        placeholder: 'https://openrouter.ai/api/v1',
        value: draft.custom_llm_base_url,
        oninput: (e) => {
          draft.custom_llm_base_url = e.target.value;
          dirty = true;
          paintSaveBar();
        }
      });

      const customModelInput = h('input', {
        type: 'text',
        class: 'input',
        list: customListId,
        placeholder: 'np. google/gemini-2.5-flash',
        value: draft.custom_llm_model,
        oninput: (e) => {
          draft.custom_llm_model = e.target.value;
          dirty = true;
          paintSaveBar();
        }
      });

      const customCard = h(
        'article',
        { class: ['provider-card', customActive && 'is-active'] },
        h(
          'div',
          { class: 'provider-card-head' },
          h(
            'div',
            { class: 'provider-card-title-row' },
            h('h3', { class: 'provider-card-title' }, 'Własny endpoint (zgodny z OpenAI)'),
            customActive && badge('Aktywny', 'accent')
          ),
          customInfo.configured ? badge('Skonfigurowany', 'ok') : badge('Opcjonalny', 'muted')
        ),
        h(
          'div',
          { class: 'preset-chips' },
          CUSTOM_PRESETS.map((preset) => {
            const matched = draft.custom_llm_base_url.trim() === preset.baseUrl;
            return h(
              'button',
              {
                type: 'button',
                class: 'chip chip-xs',
                'aria-pressed': String(matched),
                onclick: () => {
                  const prevPreset = CUSTOM_PRESETS.find((p) => p.baseUrl === draft.custom_llm_base_url.trim());
                  draft.custom_llm_base_url = preset.baseUrl;
                  baseUrlInput.value = preset.baseUrl;
                  if (!draft.custom_llm_model.trim() || (prevPreset && draft.custom_llm_model.trim() === prevPreset.model)) {
                    draft.custom_llm_model = preset.model;
                    customModelInput.value = preset.model;
                  }
                  dirty = true;
                  paintCards();
                  paintSaveBar();
                }
              },
              preset.label
            );
          })
        ),
        renderMaskedRow('custom', customInfo),
        field('Base URL', baseUrlInput),
        field('Klucz API (opcjonalny dla lokalnego Ollama)', renderPasswordField('custom', 'custom_llm_api_key', 'sk-or-v1-... lub puste dla Ollama', Boolean(customInfo.configured))),
        h('datalist', { id: customListId }, CUSTOM_MODEL_PRESETS.map((m) => h('option', { value: m }))),
        field('Model', customModelInput),
        h(
          'div',
          { class: 'provider-card-foot' },
          h(
            'button',
            {
              type: 'button',
              class: 'btn btn-soft btn-sm',
              disabled: customTesting,
              onclick: () => testProvider('custom')
            },
            icon('zap', 13),
            customTesting ? 'Testowanie...' : 'Testuj'
          ),
          renderTestFeedback('custom')
        )
      );

      cardsSlot.replaceChildren(
        h('div', { class: 'provider-grid' }, ...standardCards, customCard)
      );
    }

    function paintSaveBar() {
      saveBarSlot.replaceChildren(
        h(
          'div',
          { class: 'settings-save-bar' },
          h(
            'span',
            { class: 'section-meta' },
            dirty ? 'Masz niezapisane zmiany' : 'Klucze zapisywane są wyłącznie lokalnie w pliku .env'
          ),
          h(
            'button',
            {
              type: 'button',
              class: 'btn btn-primary',
              disabled: saving,
              onclick: saveAll
            },
            icon('check', 15),
            saving ? 'Zapisywanie...' : 'Zapisz ustawienia'
          )
        )
      );
    }

    function paintSystem() {
      const sys = data?.system || {};
      const outbox = sys.outbox || { pending: 0, done: 0, failed: 0 };
      const integ = data?.integrations || {};

      const connectors = [
        { label: 'SMTP (e-mail)', ok: Boolean(integ.smtp_configured) },
        { label: 'Kurier', ok: Boolean(integ.courier_configured) },
        { label: 'Księgowość', ok: Boolean(integ.accounting_configured) },
        { label: 'Płatności', ok: Boolean(integ.payment_configured) }
      ];

      systemSlot.replaceChildren(
        h(
          'section',
          { class: 'surface settings-section' },
          h(
            'div',
            { class: 'section-head' },
            h('h2', { class: 'section-title' }, icon('database', 17), 'System i baza danych'),
            sys.env_file_exists ? badge('Plik .env aktywny', 'ok') : badge('Brak pliku .env', 'neutral')
          ),
          h(
            'div',
            { class: 'system-grid' },
            h(
              'div',
              { class: 'system-tile' },
              h('span', { class: 'system-label' }, 'Baza SQLite'),
              h('code', { class: 'system-code' }, sys.db_path || 'data/stok.db')
            ),
            h(
              'div',
              { class: 'system-tile' },
              h('span', { class: 'system-label' }, 'Rozmiar bazy'),
              h('strong', { class: 'num' }, formatDbSize(sys.db_size_kb))
            ),
            h(
              'div',
              { class: 'system-tile' },
              h('span', { class: 'system-label' }, 'SQLite Outbox'),
              h(
                'div',
                { class: 'chip-group' },
                badge(`W kolejce: ${fmt.num(outbox.pending ?? 0)}`, Number(outbox.pending) > 0 ? 'warn' : 'neutral'),
                badge(`Gotowe: ${fmt.num(outbox.done ?? 0)}`, 'ok'),
                Number(outbox.failed) > 0 && badge(`Błędy: ${fmt.num(outbox.failed)}`, 'crit')
              )
            ),
            h(
              'div',
              { class: 'system-tile' },
              h('span', { class: 'system-label' }, 'Integracje zewnętrzne'),
              h(
                'div',
                { class: 'chip-group' },
                connectors.map((c) => badge(c.label, c.ok ? 'ok' : 'muted', c.ok ? 'check' : null))
              )
            )
          )
        )
      );
    }

    function paintAll() {
      paintStatus();
      paintSelector();
      paintCards();
      paintSaveBar();
      paintSystem();
    }

    const head = h(
      'div',
      { class: 'page-head' },
      h(
        'div',
        { class: 'page-head-main' },
        h('h1', { class: 'page-title' }, 'Ustawienia'),
        h('div', { class: 'pulse-line' }, h('span', { class: 'pulse-item' }, 'Klucze API dostawców oraz stan lokalnej bazy'))
      )
    );

    paintAll();
    root.replaceChildren(head, statusSlot, selectorSlot, cardsSlot, saveBarSlot, systemSlot);
  }
};
