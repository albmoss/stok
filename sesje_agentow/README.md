# Zapisy sesji z agentami

Całą pracę prowadziłem w T3 Code. Wątek główny (01) prowadził Gemini 4 Neon w Antigravity i zlecał zadania subagentom: Claude Opus 5.5 przez Kiro, kolejnym instancjom Neona, GPT-6 Luna przez Codex do przeglądu kodu oraz Gemini 4 Hydrogen do audytów przed publikacją. Wątek „Przygotowanie materiałów do rekrutacji” to praca nad README i prezentacją. Pominąłem tylko ostatnią sesję, w której agent eksportował te zapisy i porządkował repozytorium, bo jest w niej dużo szczegółów mojego lokalnego środowiska.

Pliki wyeksportowałem skryptem z lokalnej bazy T3 Code. Każdy plik to jeden wątek w kolejności chronologicznej: moje wiadomości, odpowiedzi agenta, jego rozumowanie, polecenia, wywołania narzędzi z wynikami i diffy plików. Na początku każdego pliku jest link do wątku nadrzędnego i do subagentów.

Co zmieniłem względem oryginału:

- ścieżki z nazwą użytkownika zamienione na `~`, a klucze, tokeny, adresy e-mail i IP na znaczniki `[UKRYTY_KLUCZ]`, `[EMAIL]`, `[IP]`,
- wyniki odczytu moich prywatnych notatek i globalnych instrukcji spoza projektu zastąpione krótką adnotacją,
- pola dłuższe niż 40 000 znaków (głównie wygenerowane dane i duże diffy) ucięte z adnotacją,
- załączone zrzuty ekranu są wymienione z nazwy, bez samych plików.

Poza tym treść i kolejność wiadomości są takie jak w oryginale. Godziny są w UTC.

| Plik | Wątek | Dostawca / model | Start (UTC) |
|---|---|---|---|
| [01](01_panel_zarzadzania_sklepem_i_zapasami.md) | Panel zarządzania sklepem i zapasami | antigravity / gemini-4-neon | 2026-12-14 05:50 |
| [02](02_shop_ai_agent_researcher.md) | Shop & AI Agent Researcher | antigravity | 2026-12-14 05:54 |
| [03](03_build_stok_backend_normalizer_samples_and_tests.md) | Build Stok backend, normalizer, samples and tests | kiro / claude-opus-5.5 | 2026-12-14 05:54 |
| [04](04_build_stok_frontend_spa_with_three_visual_variants.md) | Build Stok frontend SPA with three visual variants | kiro / claude-opus-5.5 | 2026-12-14 05:54 |
| [05](05_neon_ui_designer_3_variants.md) | Neon UI Designer (3 Variants) | antigravity | 2026-12-14 06:06 |
| [06](06_opus_5_5_kiro_high_3_clean_non_boxy_panel_variations.md) | Opus 5.5 Kiro High: 3 clean non-boxy panel variations | kiro / claude-opus-5.5 | 2026-12-14 06:06 |
| [07](07_design_critic.md) | design-critic | kiro | 2026-12-14 06:24 |
| [08](08_design_critic.md) | design-critic | kiro | 2026-12-14 06:30 |
| [09](09_neon_backend_scale_data_engineer.md) | Neon Backend & Scale Data Engineer | antigravity | 2026-12-14 06:54 |
| [10](10_neon_full_width_prototype_ui_builder.md) | Neon Full-Width Prototype UI Builder | antigravity | 2026-12-14 06:54 |
| [11](11_neon_retail_core_backend_engineer.md) | Neon Retail Core Backend Engineer | antigravity | 2026-12-14 06:57 |
| [12](12_neon_full_width_retail_ui_builder.md) | Neon Full-Width Retail UI Builder | antigravity | 2026-12-14 06:57 |
| [13](13_neon_backend_v3_engineer.md) | Neon Backend v3 Engineer | antigravity | 2026-12-14 07:34 |
| [14](14_neon_frontend_v3_ux_engineer.md) | Neon Frontend v3 UX Engineer | antigravity | 2026-12-14 07:34 |
| [15](15_neon_universal_llm_photo_scan_backend.md) | Neon Universal LLM & Photo Scan Backend | antigravity | 2026-12-14 07:47 |
| [16](16_neon_settings_photo_scan_frontend.md) | Neon Settings & Photo Scan Frontend | antigravity | 2026-12-14 07:47 |
| [17](17_neon_smb_workflow_auditor_fixer.md) | Neon SMB Workflow Auditor & Fixer | antigravity | 2026-12-14 07:55 |
| [18](18_neon_backend_v4_engineer.md) | Neon Backend v4 Engineer | antigravity | 2026-12-14 08:21 |
| [19](19_neon_frontend_v4_polish_ux_engineer.md) | Neon Frontend v4 Polish & UX Engineer | antigravity | 2026-12-14 08:21 |
| [20](20_neon_import_edge_cases_key_auto_detect_backend.md) | Neon Import Edge-Cases & Key Auto-Detect Backend | antigravity | 2026-12-14 11:01 |
| [21](21_neon_frontend_v4_complete_polish_engineer.md) | Neon Frontend v4 Complete Polish Engineer | antigravity | 2026-12-14 11:01 |
| [22](22_poteto_stack_clean_context_code_review_codex_luna.md) | Poteto Stack clean-context code review (Codex Luna) | codex / gpt-6-luna | 2026-12-14 11:13 |
| [23](23_poteto_stack_frontend_reviewer_live_qa_pstack_gemini.md) | Poteto Stack Frontend Reviewer & Live QA (pstack-gemini) | antigravity | 2026-12-14 11:13 |
| [24](24_przygotowanie_materialow_do_rekrutacji.md) | Przygotowanie materiałów do rekrutacji | antigravity / gemini-4-neon | 2026-12-14 16:39 |
| [25](25_backend_integrations_engineer.md) | Backend Integrations Engineer | antigravity | 2026-12-14 16:47 |
| [26](26_hydro_high_clean_context_frontend_live_ui_audit.md) | Hydro High: Clean-context Frontend & Live UI Audit | antigravity / gemini-4-hydrogen | 2026-12-14 18:00 |
| [27](27_hydro_high_clean_context_backend_security_public_repo_audit.md) | Hydro High: Clean-context Backend, Security & Public-Repo Audit | antigravity / gemini-4-hydrogen | 2026-12-14 18:00 |
