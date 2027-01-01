# Archived implementation plans

- [Forgejo #443 · Lost collection canvas](collection_draw_context.md) — An incoming canvas must stay live through its draw acknowledgement before the active view can change.
- [Forgejo #441 · Python transfer replacement](python_transfer_replacement.md) — Only the current endpoint and projection can begin a load, abandon its buffers or fall back to JSON.
- [Forgejo #440 · Binary transfer ownership](binary_transfer_ownership.md) — Only the current transfer can deliver a verdict, even after cancellation, popup retirement and generation reuse.
- [Forgejo #439 · Rapid plot returns](rapid_plot_returns.md) — A settled frame requires the last plot intent and the last dynamic membership to agree, including a return to the same frame.
- [Forgejo #438 · Dynamic freeze](dynamic_freeze_draw.md) — A static summary keeps the first draw pending until the new membership is applied.
- [Forgejo #437 · Plot keys](trajectory_range_keyboard.md) — The focused range retains native navigation in JupyterLab and popups.
- [Forgejo #436 · Collection camera](collection_camera_after_bootstrap.md) — A new mount restores the saved pose after the requested frame is ready.
- [Forgejo #435 · Publication SVG reuse](publication_svg_reuse.md) — A proof reuses its own small SVG across formats with a 2 MiB bound.
- [Forgejo #434 · First marked PNG](first_marked_png.md) — Waiting for the marking SMAA textures preserves the selection edges from the first export.
- [Forgejo #433 · First selection on Vulkan](first_selection_vulkan_context_loss.md) — Moving the depth lookup before the mask condition preserves the context and both marked captures in JupyterLab.
- [Forgejo #431 · Closed view cache](closed_molecular_cache.md) — Closing a view releases the portable molecular copy while preserving the source for explicit reads.
- [Forgejo #430 · Retired session openings](retired_session_opening.md) — A superseded asynchronous opening releases its completion future without waiting for cyclic collection.
- [Forgejo #428 · Exported plot navigation](exported_plot_slider.md) — The keyboard test waits for the actual slider and molecular coordinates together before pressing End.
- [Forgejo #427 · Resize during a pick](pending_pick_resize.md) — An old screen pick cannot read a new pixel layout or consume the next request.
- [Forgejo #426 · Panel state](panel_state_navigation.md) — A Studio report answers queries without opening the panel over a new canvas.
- [Forgejo #425 · Message benchmark](message_benchmark_hierarchy.md) — The 95,000-atom control measures real hides with System closed and open and checks all 9,500 residue buttons on first expansion.
- [Forgejo #424 · Nullable atom identities](nullable_atom_identity.md) — State distinguishes absent atom names from declared text and MSV verifies legacy bindings against the embedded system.
- [Forgejo #423 · Missing atom attributes](missing_atom_attributes.md) — Portable and binary loads preserve missing atom names and elements separately from declared text and display labels.
- [Forgejo #422 · Cold tab startup](collection_presentation_startup.md) — A collection waits for its presentation model to initialize before mounting the molecular child.
- [Forgejo #420 · MSVP provider validation](project_provider_validation.md) — Recovery checks the entire layout and all provider envelopes before calling project restore hooks.
- [Forgejo #419 · Add-on mount rollback](panel_mount_rollback.md) — Failed mounts release subscriptions, interrupted resumes protect the last draft and retired senders release their views.
- [Forgejo #407 · Reproducible figure panels](publication_panels.md) — Named molecular panels replay from portable inputs with native capture or structural Cycles on CPU.
- [Forgejo #408 · Mapped scalar properties](mapped_scalar_properties.md) — Whole and static regions retain explicit data, units, missing rows and editable Studio scales across recovery.
- [Forgejo #415 · Native panel handles](native_panel_handle_feedback.md) — Embedded controllers report each close and direct panel switch exactly once.
- [Forgejo #414 · Jupyter camera feedback](jupyter_camera_feedback.md) — Delayed feedback from an earlier draw cannot replace a newer explicit camera.
- [Forgejo #411 · Interaction editor after replacement](interaction_editor_replacement.md) — Studio retires the previous interaction draft when its set, analysis or system is replaced.
- [Forgejo #410 · Initial add-on workspace](initial_workspace_navigation.md) — The initial primary canvas opens the requested add-on widget once after catalog delivery.
- [Forgejo #406 · Forgejo queue reconciliation](forgejo_queue_sync.md) — The queue checker reads the complete Forgejo inventory and translates GitHub identities before comparing labels.
- [Forgejo #405 · Studio chain identities](studio_chain_identity.md) — Studio shows the molecular chain identifier and source index while keeping assembly copies distinct.
- [Forgejo #404 · Native camera projection](native_camera_projection.md) — The projection getter recognises the flat native Mol* camera snapshot.
- [Forgejo #403 · Project Movie edits](project_legacy_movies.md) — MSVP keeps editable v1 keys and checks unsaved tabs before a live save or dismissal.
- [Forgejo #402 · Editable Movie v1 validation](legacy_movie_validation.md) — Direct import and authoring share the v1 validator and strict atomic JSON writer.
- [Forgejo #401 · Full session replacement](session_replacement_state.md) — A camera-free MSV clears old Movie keys and camera state even when the destination already has a renderer command queued.

- [Forgejo #399: PNG sample precision](producer_png_precision.md) — Figure bundles retain the original 16-bit samples and verify a change in the low byte.
- [Forgejo #398: Late live PNG replies](late_python_png_reply.md) — Correlated capture, committed cameras and validated atomic output prevent stale PNG substitution.

- [Forgejo #8: Exported-page cold review](export_rework_rough_edges.md) — The core Chromium lane verifies the real HTML on its own, offline and without external requests.
- [Forgejo #349: Missing Beartype notice](notebook_missing_beartype_notice.md) — A fresh JupyterLab kernel shows the installation notice once and renders both dialanine views on the integrated development branches.
- [Forgejo #366: Add-on site placement and picking](addon_site_placement_and_picking.md) — Real PharmacophoreMT controls confirm points in empty and loaded canvases and pick individual sites by key across presentations.
- [Forgejo #379: Worker completion delivery](addon_owner_loop_completions.md) — The add-on API posts once to the actual kernel or Qt owner loop and retires pending jobs on View close.
- [Forgejo #377: Molecular change notifications](molecular_change_notifications.md) — Add-ons receive accepted molecular edits after reconciliation and can retire their own derived regions in the native canvas.
- [Forgejo #376: Molecular validity for derived shapes](derived_addon_shape_validity.md) — Declared shapes retire on accepted molecular edits, verified against live Mol* geometry from an OpenCASTp result for 181L.
- [Forgejo #375: Logical shape references](addon_shape_references.md) — Add-ons resolve restored logical shapes through Studio history and preserve unrelated same-tag replacements.
- [Forgejo #362: Independent add-on results](independent_addon_result_plots.md) — Floating plots use opaque keys for tied saved poses and for results with unavailable geometry.
- [Forgejo #374: Region centroid anchors](section_region_centroid_anchor.md) — Sections resolve tagged regions in the current structure and persist the fixed plane through navigation and state recovery.
- [Forgejo #373: Exported HTML camera revision](exported_html_camera_revision.md) — Direct controller replay accepts the peer revision marker and draws the saved camera without an unknown-operation warning.
- [Forgejo #372: Active selection indices](active_selection_explicit_indices.md) — Session restoration and public index lists follow the same path and preserve ordered atom identities.
- [Forgejo #367: Explicit chemical-state loading](explicit_chemical_state_projection.md) — Independent views project and persist one chosen state while retaining source chemistry and correspondence.
- [Forgejo #370: Shape focus duration](shape_focus_duration_unit_policy.md) — Direct millisecond conversion preserves integer durations under both application unit policies.
- [Forgejo #371: Interaction-site focus](interaction_site_focus_bounds.md) — Full glyph bounds survive session recovery and fit the native viewport after focus.
- [Forgejo #42: Mirror picking fixture](mirror_picking_fixture_camera_clipping.md) — The clipping and physical-pixel controls pass the complete hosted Linux core lane.

- [#400: Idle peer-camera echo](multi_canvas_export_startup.md) — Endpoint-local native bounds no longer turn unchanged viewpoints into repeated resets; full plot and bidirectional mirror receiving preserve draw and snapshot semantics.
- [#394: Focused DataCard receiving](datacard_keyboard_focus_receiving.md) — Real document/input focus and bounded failure observations protect native keys through actual sandbox and Trusted Types popup refusal.
- [#401: Documentation kernel transport](documentation_kernel_tcp_port_collision.md) — Task-local absolute IPC endpoints preserve four-worker execution and pass all 25 unchanged notebooks after a native TCP bind collision.

- [#344: Primary capture presentation](jupyter_moving_capture_current_projection_timeout.md) — The primary's existing clock retains a coherent frame until its native draw; full moving/hidden/Movie/lifecycle receiving preserves deadlines and runnable science.
- [#399: Source diagnostic preparation](focused_source_diagnostic_preparation.md) — Canonical prerequisites, portable explicit Node selection and private, typed failure/readiness diagnostics receive actual owner/kernel boundaries.

- [#321: Trajectory plot precision](trajectory_plot_numeric_precision.md) — Significant-digit labels, stable finite normalization, fifteen Decimal controls and current-SVG lifetime receiving resolve the numerical source defect; #400 retains independent HTML startup.

- [Popup context metadata](hosted_popup_context_menu_receiving.md) — #305 reproduces and fixes unchanged-frame metadata dismissal, preserving real navigation invalidation through complete hosted controls and scientific mirror.
- [Revised annotation native picking](updated_annotation_pick_receiving_timeout.md) — #325 receives the native pending-read repair on the actual edited label and both endpoint markers; the original old event order remains unproved.

- [Plot navigation and Python authority](trajectory_plot_seek_skips_python_authority.md) — #314 receives its delivered causal fix through the complete three-host source checkpoint; artifact and final acceptance stay separate.
- [Failed factory ownership](failed_factory_retains_owned_view.md) — #316 receives its delivered causal fix through the complete three-host source checkpoint; artifact and final acceptance stay separate.
- [Rejected state preserves open work](direct_state_rejection_erases_scene.md) — #317 receives its delivered causal fix through the complete three-host source checkpoint; artifact and final acceptance stay separate.
- [Independent cleanup after close errors](view_close_failure_blocks_cleanup.md) — #318 receives its delivered causal fix through the complete three-host source checkpoint; artifact and final acceptance stay separate.
- [Plot pixel dimensions](trajectory_plot_pixel_dimensions.md) — #322 receives its delivered causal fix through the complete three-host source checkpoint; artifact and final acceptance stay separate.
- [Empty Whole summaries](empty_whole_summary_queries_none.md) — #323 receives its delivered causal fix through the complete three-host source checkpoint; artifact and final acceptance stay separate.
- [Standalone HTML View ownership](standalone_html_retains_owned_view.md) — #324 receives its delivered causal fix through the complete three-host source checkpoint; artifact and final acceptance stay separate.

- [Hosted shape-click receiving](hosted_shape_click_selection_timeout.md) — #388 retains its original causal limit and closes after the unchanged single-click selection/marker sequence and repaired native picking pass the complete 63-entry source gate.

- [Actual-Jupyter Movie seek](jupyter_movie_seek_pending.md) — #396 adopts corrected kernel transport and receives ten same-kernel edit/seeks plus all eight phases on current scientific source; shared-prefix and final artifact gates stay separate.

- [#397: Popup work-file readiness](moving_work_file_popup_readiness.md) — Requires a positive role/owner before work-file operations and receives the complete canonical lifecycle.

- [#395: Integrated Movie key receiving](movie_story_saved_key_action.md) — Edits the current saved-key action while retaining scientific, encoder, session and offline assertions.

- [#391: Plot stream and static bootstrap](plot_authority_streamed_reply_receiving.md) — Receives exactly-once widget replies and hidden/revealed real exports through bounded timer polling.

- [#244: Scientific mirror allowance](scientific_mirror_aggregate_budget_recurrence.md) — Retains the complete 480-second mirror and separate 300-second controls, with every operation deadline unchanged.

- [Initial notebook startup](initial_jupyter_canvas_timeout_audit.md) — #384 receives the accepted ipykernel >=7.4.0 host profile, causal controls and normal TcTIM draw, preserving historical uncertainty and separate final gates.

- [DataCard applied-frame receiving](datacard_applied_frame_receiving.md) — #394 waits for the actual trajectory publication and coherent native/slider values, with a real concurrent-layout control and unchanged product deadlines.

- [Movie keyboard authoring](movie_authoring_keyboard_and_key_actions.md) — #393 receives workflow tabs, labelled content and exact-time saved-key actions in the primary and both popup endpoints, retaining the full native authoring/export guard.

- [Runtime source and scene ownership](runtime_source_replies_require_scene_lock.md) — #392 serves immutable bootstrap replies on the connector caller thread during scene edits, with causal and actual-Jupyter controls.

- [Retired notebook molecular data](retired_notebook_molecular_data.md) — #356 releases owned render closures and native strong cache keys, with causal controls, current actual-Jupyter release and qualified thirty-cycle lifetime receiving.

- [Nested scientific receiving provenance](nested_jupyter_receiving_provenance.md) — #364 verifies actual inner imports, receives owner observer integration and narrows historical claims through the normative attribution rule.

- [Controls/scientific receiving partition](controls_scientific_mirror_receiving_partition.md) — #244 gives the complete independent scientific mirror its own mandatory bounded core entry, retaining all assertions and operation deadlines.

- [Native symmetry receiving provider](native_symmetry_receiving_provider.md) — #390 reads periodic cells through the native provider and preserves real frame, cell, box, edit and popup assertions.

- [Native synchronous picking readiness](native_synchronous_picking_readiness.md) — #389 preserves synchronous picks during pending native GPU reads, with source-byte guards and two real independent-view controls.

- [Source checkpoint guard/artifact recovery](source_checkpoint_guard_and_artifact_recovery.md) — #386 receives all Python source hosts and 25 notebooks, preserves command/path contracts and attributes logs only to their producing execution.

- [Native source UTF-8 recurrence](source_guards_utf8_recurrence.md) — #169 receives all twelve original Unicode-failing cases on native Windows, retaining independent path-identity and full-gate limits.
- [Windows WebM codec selection](windows_movie_webm_encoder.md) — #385 receives automatic AV1, explicit-codec refusal and 61 codec/export cases on each source host with original native encoder receipts.

- [#371: The standard TypeScript project check declares the libraries used by Movie, preserving the emission target.](typescript_project_standard_libraries.md)

- [#370: Runtime, unit and harness builds keep the installed Mol* source even when a stale inspection checkout exists.](molstar_implicit_source_override.md)

- [#367: Complete Python Movie recipes admit empty colour layers in the offline TypeScript player.](movie_complete_recipe_empty_colour_layer.md)

- [#366: Python and Studio share loop-independent Movie completion and actual runtime control.](movie_python_studio_completion.md)
- [#365: Movie async admission and bounded commits receive actual Jupyter across scene owners.](movie_async_scene_ownership.md)

- [#352: Optional keyword changes preserve positional/variadic binding checks while every signature drift still requires review.](public_api_optional_keyword_classification.md)

- [#351: Ordered native page/profile/window retirement preserves graphics cleanup, including failed independent result initialization.](qt_independent_window_teardown_abort.md)
- [#350: A reviewed snapshot guards 954 public callables, properties and constructors with explicit stability and signature-change review.](public_api_contract_snapshot_pre_1_0.md)

- [#348: The scene-contracts guard navigates real native structures and rejects stale memberships.](scene_contract_test_uses_foreign_frame.md)

- [#347: Source atom positions survive Molstar sorting across picking, geometry, colors and recovered scenes.](source_atom_indices_after_molstar_sort.md)

- [#346: Native-validated structure append preserves interaction coverage and identities through recovered sessions; arbitrary edits still invalidate.](append_structures_interaction_coverage.md)

- [#337: Interaction query answers and failures belong only to their requesting canvas; complete native integration is received.](interaction_frame_query_crosses_canvas_owners.md)
- [#338: Dynamic queries return complete frame-scoped memberships, preserving empty/frozen geometry across canvases.](dynamic_region_queries_cross_renderer_frames.md)

- [#344: Weak native font-content metadata avoids repeated atlas uploads and receives all twelve actual Jupyter stopped/moving captures.](jupyter_moving_capture_residual_uploads.md)

- [#343: Contended transfer replies survive molecular ownership, with close-before-reply ordering and canonical Jupyter/native Qt receiving.](jupyter_rebuild_waits_for_begin_ack.md)

- [#342: Qt shell and channel share their persistent scene identity, with native continuous capture, empty/frozen regions and constructor-failure cleanup received.](qt_shell_runtime_identity.md)

- [#339: Applied native-cell feedback records the canonical box without reissuing scene geometry.](applied_box_feedback_reprojects_geometry.md)
- [#340: Coordinate-only callouts retain their font texture while glyph centres, bounds, images and picking stay coherent.](moving_annotations_reupload_font_textures.md)
- [#341: Initially empty regions retain identity and latent style, then materialize through repeated memberships.](initially_empty_region_loses_definition.md)

- [#336: Popup scene requests survive bounded molecular loading, keep the canonical bootstrap barrier and recover visibly from lost/late replies through Retry.](popup_snapshot_expires_during_molecular_load.md)

- [#330: Camera-relative callout presentation now matches the consumed render camera, native loci and image/picking passes.](camera_relative_callout_draw_phase.md)
- [#331: Navigation revisions reject old stopped feedback and the complete obsolete frame/cell/playback envelope.](late_playback_feedback_overwrites_python_seek.md)
- [#332: Dynamic recipes recover their saved molecular frame, including empty membership, through state and session files.](dynamic_region_restore_uses_wrong_structure.md)
- [#333: One owned playback interval gives pending projections a bounded presentation opportunity and releases timers on disposal.](playback_outpaces_frame_presentation.md)
- [#334: Native box receiving has its own mandatory core entry, retaining every assertion and the original suite budgets.](studio_accumulated_browser_budget.md)
- [#335: Owned camera cancellation resolves the native pose at commit, preserving physical input applied before that commit.](cancelled_camera_reset_erases_input.md)

- [Native simulation-box convergence](box_display_lags_native_trajectory.md) — #329 follows raw row-vector cells without Python and preserves explicit cell choices across native widget/popup navigation, replacement, hide and clear.

- [Trajectory-shape convergence](trajectory_shape_refresh_loses_latest_frame.md) — #328 coalesces overlapping updates to the latest frame and creates first shapes on the actual frame, guarded by real pentalanine meshes and completed draws.

- [Simulation-box persistence](box_display_missing_from_saved_work.md) — #326 retains semantic cell display through state/session, extraction and history, with real completed-draw restoration.
- [Simulation-box stroke units](box_display_width_units.md) — #327 converts explicit physical lengths, rejects invalid widths without scene changes and receives actual mesh widths.

- [Canvas popup addon catalogue](canvas_popup_omits_addon_catalogue.md) — #300 reprojects current addon metadata without live widget replay; actual Jupyter and both popup lifecycles pass separately from human/Qt qualification.

- [Addon diagnostic transport](addon_panel_pending_metadata.md) — #297 admits inherited host metadata helpers during managed-edit recovery without unblocking scientific or stale scene commands.
- [Addon stylesheet lifetime](addon_panel_stylesheet_lifetime.md) — #298 keeps host CSS outside replaceable ESM content and removes it with the owning widget.

- [Numeric region extraction](extraction_numeric_region_recipe.md) — #296 transfers numeric selection recipes through the atom map without regex errors or replay in the new index universe; preserves identity extraction, colors and session round trips.

- [Portable source-pair input rejection](source_pair_pandas_guard_portability.md) — #295 replaces implicit shell exit with explicit rejection; original ZIP/JUnit verifies all fourteen guard cases on Linux, Windows and macOS while the separate general matrix remains pending.

- [SPDX-compatible build backend](build_backend_spdx_compatibility.md) — #292 aligns the Setuptools minimum and verifies project/font notices through wheel, sdist and rebuilt wheel on minimum/current tools.
- [Conda provider v2.3.0](conda_provider_2_3_adoption.md) — #293 pins local build/upload and promotion while preserving package-test, qualification and evidence gates; no publisher is executed.

- [Independent chemical-domain receiving](chemical_domain_source_receiving.md) — #269 receives reference-state projection, unknown hierarchy and protected copies with successful original Windows/macOS cells plus full corrected Linux Python/browser/notebook execution.

- [Python player frame notifications](python_player_omits_frame_notifications.md) — #291 delivers accepted-state callbacks for Python navigation/playback, deduplicated feedback, ordered reentrancy and closed-view cleanup.

- [Coverage dependency advisories](js_coverage_glob_minimatch_advisories.md) — #289 qualifies tooling-only glob/minimatch overrides, a clean audit and real traversal; empty source coverage is tracked separately in #290.

- [Native copy consumer receiving](native_copy_contract_receiving.md) — #259 qualifies independent molecular/analysis/visual edits, retained snapshots and copied-session/remapping behavior in source.

- [Qt Load dialog completion](qt_load_dialog_completion_readiness.md) — #287 receives genuine filename input and observed dialog results with hosted 14/14 recovery; manual smoke remains deferred.

- [Studio Load polish](studio_load_usability_and_file_selection.md) — #286 simplifies short-canvas loading, keeps its action visible and adds explicit host-file acquisition.
- [Visible Qt Load guard](qt_studio_load_guard_uses_hidden_form.md) — #287 replaces hidden DOM activation with paint-synchronized real input, file dialogs and replacement.

- [Dedicated Studio Load](studio_loader_before_system.md) — #265 separates molecular input from System inspection, preserves drafts/navigation and guards floating Welcome, compact layout and popups.

- [Qt repeated molecular loading](standalone_qt_live_demo_reload.md) — #35 receives the maintainer's ten visible replacements alongside the guarded transport/pixel fix.
- [Python 3.14 admission](extend_python_support_to_3_14.md) — #93 adopts frozen policy-v1.5.10, its canonical badge and passing hosted owner conformance.
- [Help keyboard and adaptive layout](help_keyboard_and_responsive_layout.md) — #284 receives real Qt H/h, focus/Escape ownership and host-relative Help sizing.
- [Optional Qt child imports](qt_probe_eager_optional_import.md) — #283 defers helper dependencies to main and guards collection without site packages.
- [Qt status details](qt_status_presentation.md) — #279 uses explicit status kinds and supports full-text copying in fullscreen.
- [Qt normal window geometry](qt_window_geometry_restore.md) — #280 restores normal size and maximized state separately, with explicit-size precedence.
- [Qt shortcut Help](qt_host_shortcut_help.md) — #281 exposes native capabilities in shared Help and names source restoration explicitly.
- [Read-only export provenance](read_only_export_provider_provenance.md) — #282 preserves and asserts the selected scientific provider in the real child guard.

- [Live Qt workbench](qt_local_shell_uses_export_only_authority.md) — #270 restores shared Python authority, validated preferences and canvas keyboard/menu ownership.
- [Independent Qt hosts](qt_hosts_share_default_profile.md) — #271 isolates profiles and guards two native windows, late sends and normal owned-file cleanup.
- [Qt download destinations](qt_local_downloads_have_no_native_destination.md) — #272 accepts/cancels native downloads and exports the current portable scene.
- [Movie export draw barrier](movie_export_captures_before_camera_draw.md) — #273 waits for each requested camera draw before image capture.
- [Qt movie camera replies](standalone_qt_movie_camera_snapshot.md) — #36 receives fresh camera state, exports actual orbit frames and times out cooperatively.

- [Compressed-body dependency advisory](body_parser_compressed_request_advisory.md) — #266 updates body-parser/qs, extends the known-range guard and passes live audit plus all 44 core browser suites.

- [Box-analysis fixture ordering](box_assignment_fixture_invalidates_analysis.md) — #263 initializes the cell before fresh analysis and retains selective invalidation and visible-edge assertions.

- [Molecular load history boundary](replacement_load_retains_scene_history.md) — #262 clears stale Undo/Redo on successful molecular load/reset, preserves rejected loads and retains first-load shapes.

- [Complete issue-board receiving](devguide_issue_board_truncation.md) — #261 replaces the 200-item window with paginated, issue-only state/label receiving and verifies the full live queue.

- [CI cancellation](ci_jobs_ignore_cancellation.md) — #256 makes test/PR/Qt diagnostic gates cancellation-aware, guarded locally and received through three ordinary hosted cancellations without force.
- [Current CI watermark](ci_backlog_retired_python313_cell.md) — #260 accepts the real eight-cell 3.14 receipt, rejects incomplete evidence and retains independent recovery watermarks.

- [Visible shape-only geometry](shape_only_geometry_not_visible.md) — #257 frames initial geometry; Diego confirms real PHMT Render/Clear and caller-sphere preservation after hosted core guards pass.

- [Modern canvas controls](retire_classic_canvas_controls.md) — #258 retires Classic and adopts Standard/Cinema viewer modes and Compact/Cinema controls, with legacy UI normalization.

- [Canvas popup text caret](canvas_popup_blinking_text_caret.md) — #251 prevents default text-selection on the controls-reveal rectangle while preserving keyboard focus.
- [Studio background contrast](studio_background_contrast.md) — #254 records the contrast experiment and its subsequent maintainer-requested restoration of the original opacity cycle.
- [Studio proportional dimensions](studio_proportional_dimensions.md) — #255 enlarges default cards, reserves canvas-control space and preserves deliberate geometry.

- [Studio unlocked default](studio_default_unlocked_background.md) — #252 allows background rotation initially and preserves explicit lock choices.
- [Studio popup fullscreen](studio_popup_fullscreen_control.md) — #253 adds a local, keyboard-accessible header action with event-driven state and listener disposal.

- [Studio handoff from canvas popup](studio_remains_in_canvas_popup_after_popout.md) — #250 hides/restores the source panel, preserves notebook layout, and guards blocking and docked repetition.

- [Studio popout/fullscreen ordering](studio_popup_exits_canvas_fullscreen.md) — #249 closes without runtime changes; browser-controlled fullscreen loss is accepted with recovery through the existing button.

- [Initial Welcome human retest](initial_welcome_human_retest.md) — #247 closes after Diego confirms the flash is gone; earlier persistence remains unexplained.

- [Initial molecular Welcome](welcome_card_flashes_on_initial_molecular_view.md) — #247 retains the initial guarded fix, reopening evidence and subsequent human acceptance.
- [README provider status](readme_pharmacophore_addon_status.md) — #248 reports PharmacophoreMT's declared minimal status verbatim and corrects shared-vocabulary prose, with installed-provider table guards.

- [Addon entry-point import order](addon_entrypoint_partial_initialization.md) — #233 separates type declarations from discovery and retries only initializing providers; real metadata/import/lifecycle guards preserve invalid-contract diagnostics.
- [JavaScript advisory remediation](locked_javascript_dependency_advisories.md) — #242 repairs nine transitive advisories without changing Mol* 5.4.1 and adds offline range guards plus live registry gates.
- [Panel popup controller access](panel_popup_private_controller_access.md) — #246 uses the public message route and preserves popup ordering; real TypeScript and popup browser guards pass.

- [Addon window lifecycle](addon_popup_panel_lifecycle.md) — #245 gives each window its own widget, addresses mount/state delivery, validates action ownership and releases only the closing owner's resources.
- [Widget trajectory summary](widget_trajectory_summary_dispatch.md) — #239 confirms c9471fe3 dispatch with actual 17-fps receiving in original and popup controllers, without an unknown-op warning.

- [Shape-only workspace availability](shape_only_canvas_workspace.md) — #240 makes Studio/Add-ons accessible without atoms and separates Welcome from molecular hierarchy, with real owned geometry and both popup types guarded.

- [Scientific popup guard budget](scientific_popup_guard_budget.md) — #244 scopes the expanded controls guard to 300 seconds; exact hosted source completes all three scenarios and core 43/43 without weaker assertions.

- [Core and experimental Qt gates](core_and_experimental_qt_gates.md) — #231 separates native Qt diagnostics from required core/release checks and recovery, with actual collection and fail-closed guards.

- [Temporary resource owner review](temporary_resource_owner_review.md) — #200 records applicable owners, caller protection, managed cleanup, retained evidence and bounded Qt/forced-termination exceptions.
- [Headless export resources](headless_export_resource_ownership.md) — #228 renders from read-only packages with managed HTML and explicit browser/thread/socket close.
- [Browser fixture resources](browser_fixture_resource_ownership.md) — #229 gives exported fixtures a managed suite/runner lifetime through browser verification, preserving caller output.
- [Preview interruption](preview_interrupt_deadlock.md) — #230 exits the actual server on Ctrl-C without same-thread shutdown deadlock.

- [`studio_absolute_annotation_focus.md`](studio_absolute_annotation_focus.md) — #223: Live tagged annotation Focus uses Annotation.focus, including absolute coordinates; broken anchors and exported-host availability remain explicit.
- [`studio_work_persistence.md`](studio_work_persistence.md) — #224: Studio saves/restores JSON state and experimental MSV through the public owners, with Python-host paths, explicit overwrite/restore declarations, persistent drafts and correlated replies.
- [`studio_visibility_and_workflow_guidance.md`](studio_visibility_and_workflow_guidance.md) — #225: Visible/Hidden/Hidden by layer replaces interaction enablement wording; counts respect layer visibility. Folded examples explain loading, structure coverage, geometry and persistence.
- [`workbench_figure_state.md`](workbench_figure_state.md) — #227: Optional state-v2 workbench figure settings prevalidate and restore through the FigureSpec owner; Whole preserves the existing recipe and explicit reset clears it.

- [`region_system_query_scope.md`](region_system_query_scope.md) — #218: Resolve default system queries through the region atom scope while preserving global structural attributes.
- [`retired_handle_queries.md`](retired_handle_queries.md) — #219: Apply the existing current-handle check to public molecular queries and layer membership reads.
- [`region_mode_history.md`](region_mode_history.md) — #220: Add digested Region.set_mode and route assignment through it; retain private automatic transitions.
- [`public_handle_type_annotations.md`](public_handle_type_annotations.md) — #221: Correct the owner return annotations and resolve membership type hints at runtime.
- [`interaction_visual_state_ownership.md`](interaction_visual_state_ownership.md) — #222: Expose detached read-only properties, retain explicit setters, and use private backing state for internal frame queries and remapping.

- [`canvas_context_menu_target_actions.md`](canvas_context_menu_target_actions.md) — #179: contextual molecular/object/occurrence workflows and adaptive adjacent menus accepted; native scope availability and Annotation naming guarded.
- [`cinema_and_controls_reveal_policy.md`](cinema_and_controls_reveal_policy.md) — #180: Cinema, configurable reveal area, two-second discovery and smooth whole-controls fade accepted and guarded.

- [`qt_probe_html_ownership.md`](qt_probe_html_ownership.md) — #178: parent-owned HTML survives real Qt reads and cleans on success/failure/timeout; eight lifecycle regressions and both original probes pass.
- [`quarantined_digesters_await_a_decision.md`](quarantined_digesters_await_a_decision.md) — #78: retain developer-only quarantine for 1.0; restoration rule adopted, no deletion.
- [`clarify_linux_only_standalone_qt_support.md`](clarify_linux_only_standalone_qt_support.md) — #97: distinguish core installed coverage from experimental Qt and remote hosts.
- [`public_pip_installation_promise.md`](public_pip_installation_promise.md) — #95: correct public installation/update commands and core backend claims.
- [`ackredit_portable_guide_publication.md`](ackredit_portable_guide_publication.md) — #152: verified portable attribution guide publication; later central refresh remains separate.
- [`historical_github_releases_superseded.md`](historical_github_releases_superseded.md) — #82: maintainer declines historical backfill; verified 0.24.0 supersedes the work.
- [`historical_npm_runtimes_superseded.md`](historical_npm_runtimes_superseded.md) — #89: maintainer declines missing historical runtimes; preserve CDN limitations and publication checks.


- [`noarch_conda_launchers_missing_on_windows.md`](noarch_conda_launchers_missing_on_windows.md) — #101: build 1 passes staged and public Windows installed-command checks; exact promotion and historical broken file retained.

- [`installed_scientific_cli_fixture_namespace.md`](installed_scientific_cli_fixture_namespace.md) — #153: fixture-only namespace and isolated direct CLI qualified with four fresh installed import guards.
- [`interactions_e2e_repeated_python_startup.md`](interactions_e2e_repeated_python_startup.md) — #154: fresh-state fixture worker and all mandatory scenarios qualified under the normal deadline.
- [`box_edit_silent_provider_failure.md`](box_edit_silent_provider_failure.md) — #155: verified cell edits qualified with 44 real installed box guards; historical old-provider refusal preserved.

- [`trajectory_plot_card_lifecycle.md`](trajectory_plot_card_lifecycle.md) — #143: retained multi-card state, tagged/all hide and clear, restoration and frame remapping qualified on the public pair; executable guide completed.

- [`style_value_isolation.md`](style_value_isolation.md) — #149: nested applied recipes detach from Whole; strengthened guard, installed development wheel and exact-source qualification complete.

- [`trajectory_plot_numeric_axis.md`](trajectory_plot_numeric_axis.md) — #150: numeric x geometry, deterministic frame seeking and finite-input refusal qualified against the public pair.

- [`movie_stop_camera_drift.md`](movie_stop_camera_drift.md) — #177: stop restores the observed camera through a fresh Mol* draw; mutation guard and exact-source/core qualification pass.

- [`annotation_anchor_contract.md`](annotation_anchor_contract.md) — #146: typed atom/coordinate anchors, offsets, leaders and lifecycle qualified against the public pair.
- [`state_identity_topology_cache.md`](state_identity_topology_cache.md) — #147: frame-independent identity and same-size edit cache invalidation preserve correct atom correspondence.
- [`load_prevalidation_mutation.md`](load_prevalidation_mutation.md) — #148: conversion/identity/append prevalidation preserves prior scene, messages, analyses and history.

- [`bounded_interaction_inspection_pages.md`](bounded_interaction_inspection_pages.md) — #142: public bounded inspection pages remain readable beyond render limits without whole-query materialization.
- [`native_interaction_h5msm_save.md`](native_interaction_h5msm_save.md) — #144: named complete H5MSM export/reload preserves scientific data and refuses non-atomic destination changes.
- [`interaction_observation_actions.md`](interaction_observation_actions.md) — #145: current-page participant select/focus rejects stale identities and preserves compound atom membership.

- [`interactions_minimum_before_1_0.md`](interactions_minimum_before_1_0.md) — #114: native Interactions, documentation and exact public-pair qualification delivered; future 1.0 recertification retained in the release plan.
- [`align_interactions_with_molsysmt_families.md`](align_interactions_with_molsysmt_families.md) — #140: nine explicit family wrappers and role/image projections qualified with published MolSysMT 0.23.0.
- [`multiple_system_loading_contract.md`](multiple_system_loading_contract.md) — #151: single-entry batch/progressive composition, source maps, first-box policy and Studio qualified with the public pair.

- [`npm_publication_rejects_synchronized_version.md`](npm_publication_rejects_synchronized_version.md) — #176: accept synchronized release manifests, guard with real npm and recover publication from the unchanged canonical tag; upload accepted with signed provenance.

- [`automatic_source_version_retags_development.md`](automatic_source_version_retags_development.md) — #175: rebuild/reinstall the development runtime before source validation while preserving dispatch-only candidate tags; policy/workflow and eight real offline exports pass.

- [`automatic_source_pair_runtime_version.md`](automatic_source_pair_runtime_version.md) — #173: initial canonical source binding passes bounded export checks; its automatic-event policy conflict is corrected by #175, preserving the original failed attempt.
- [`hosted_core_inactive_backlog_gate.md`](hosted_core_inactive_backlog_gate.md) — #174: exact hosted evidence permits only the inactive backlog control while rejecting omitted scientific checks; live staging/core verification and 66 evidence guards pass.

- [`temporary_candidate_tags_change_release_history.md`](temporary_candidate_tags_change_release_history.md) — #171: remove only owned local version tags after installation; staged metadata stays exact and 208 installed capability checks pass.
- [`movie_done_precedes_final_canvas_draw.md`](movie_done_precedes_final_canvas_draw.md) — #172: shared fresh-draw synchronization makes Movie completion observe the final camera; both unit cases and three affected browser suites pass.

- [`source_guards_use_platform_encoding.md`](source_guards_use_platform_encoding.md) — #169: explicit UTF-8 source readers and guard; native Windows/Linux/macOS source suites pass.
- [`source_pair_omits_scientific_workflows.md`](source_pair_omits_scientific_workflows.md) — #170: exact-source Linux CI executes all 39 core browser suites and 25 notebooks; published/staging gates stay independent.

- [`documented_whole_mask_queries.md`](documented_whole_mask_queries.md) — #160: resolve CA/PHE queries into atom-index masks; actual tutorial cells, all 25 notebooks and strict Sphinx build pass.

- [`explicit_interaction_selection_mode_names.md`](explicit_interaction_selection_mode_names.md) — #168: canonical query names in Python/Studio, targeted v1 filter migration to extension v2, public rejection guards and real provider/browser qualification.

- [`region_enablement_and_visibility.md`](region_enablement_and_visibility.md) — #167: enable/disable preserves region configuration; enabled Hide masks Whole in every representation state, with Python/Studio/session guards and human retest pending.

- [`group_panel_unit_dom_missing_query_selector.md`](group_panel_unit_dom_missing_query_selector.md) — #166: scoped option lookup and prepend support repair the GroupPanel test DOM; the focused owner passes 35 tests and the complete JS unit lane passes 322.

- [`welcome_card_flashes_during_system_rebuild.md`](welcome_card_flashes_during_system_rebuild.md) — #164: explicit pending-load state prevents transient Welcome during rebuilding; DOM insertion guard, empty/failure controls and 39 core browser suites pass.
- [`automatic_source_regions_corrupt_unicode_labels.md`](automatic_source_regions_corrupt_unicode_labels.md) — #165: source regions preserve Unicode labels and deterministic duplicate suffixes; batch/progressive identity, session guards and actual Studio card checks pass.

- [`amber_test_environments_missing_openmm.md`](amber_test_environments_missing_openmm.md) — #163: provision the AMBER backend in all scientific test/development recipes; the real complementary-file workflow and full exact-source suites pass on Linux, macOS and Windows.

- [`scientific_test_environments_missing_rdkit.md`](scientific_test_environments_missing_rdkit.md) — #161: provision RDKit for real chemical fixtures in all test/development recipes; the guard rejects three omissions and the native source-pair matrices collect their scientific cases.

- [`interactions_materialization_guard_shared_wrapper.md`](interactions_materialization_guard_shared_wrapper.md) — #162: profile the concrete serializer rather than shared decorators; a real serialization control and the 22-case scene module verify the bounded large-frame guard.

- [`compound_interaction_projection_dispatches_per_group.md`](compound_interaction_projection_dispatches_per_group.md) — #141: bounded public geometry batches preserve projection semantics and cut the measured 1,000-observation preparation to 281–291 ms; real-call guards and the complete Interactions browser suite pass.

- [`source_pair_ci_for_direct_main_pushes.md`](source_pair_ci_for_direct_main_pushes.md) — #137: direct-main Python 3.14 validation, preserving manual frozen-candidate identity checks; three native source-pair jobs pass.
- [`source_pair_provider_pin_below_runtime_floor.md`](source_pair_provider_pin_below_runtime_floor.md) — #138: exact released MolSysMT 0.22.4 replaces the obsolete provider below the runtime floor; installed audits and native/scientific suites pass.
- [`dependency_inventory_paths_are_not_portable.md`](dependency_inventory_paths_are_not_portable.md) — #139: portable relative inventory keys prevent false Windows drift; native Windows full-suite qualification passes.

These documents describe completed implementation work whose rationale may still
be useful. They are historical records, not current instructions or API
references. Current behavior is defined by code, tests, durable contracts, and
user/developer documentation.

- [`styles_first_slice.md`](styles_first_slice.md)
- [`styles_second_slice_and_project_config.md`](styles_second_slice_and_project_config.md)
- [`elastnetmt_addon_plan.md`](elastnetmt_addon_plan.md)
- [`molsysmovie_plan.md`](molsysmovie_plan.md)
- [`standalone_qt_prototype_plan.md`](standalone_qt_prototype_plan.md)
- [`canvas_panel_transition.md`](canvas_panel_transition.md)
- [`canvas_panel_taxonomy_2026_04.md`](canvas_panel_taxonomy_2026_04.md)
  — the two-panel `Navigate` / `Workbench` model MolSysViewer did **not** build; Studio
  and its ten subpanels shipped instead. Kept for the map-vs-inventory distinction and
  the navigator alternatives, not for its layout.
- [`digest_every_public_callable.md`](digest_every_public_callable.md)
  — gate 9, done 2026-08-12: 448 public callables digested, 0 undigested, 29 exempt with
  a stated reason, 0 argument names without a digester. Read for the finding rather than
  the plan: decorating surfaced more defects than it introduced, and the 29 exemptions are
  why the gate could reach zero honestly.
- [`migrate_the_standardizer_to_alias_tables.md`](migrate_the_standardizer_to_alias_tables.md)
  — the imperative standardizer became declared `AliasTable`s. Read for the finding
  rather than the plan: the code it replaced tested a caller string nothing produces, so
  it had never renamed anything, and `view.get(element='group', index=True)` raised.
- [`standalone_performance_and_depythonization.md`](standalone_performance_and_depythonization.md)
  — **its premise is dead.** It argues from Numba JIT cold-start latency and MolSysMT is
  now Rust. The de-pythonization argument may survive; the latency figures do not. Do not
  plan from it without re-measuring.

Resolved defect reports, kept for their evidence:

- [`interactions_query_dock_cannot_stage.md`](interactions_query_dock_cannot_stage.md) — #158, correlated successful Studio queries activate the public selection owner before staging A/B; stale replies do not.
- [`interactions_display_filter_changes_calculation.md`](interactions_display_filter_changes_calculation.md) — #159, calculation atom scope is explicit and independent of display A/B; the real browser guards 20 calculated observations and one drawn occurrence.

- [`extracted_interaction_repeated_structures.md`](extracted_interaction_repeated_structures.md)
  — #156, repeated-structure extraction retains every interaction display destination, the first current-frame copy, source maps and session restoration.
- [`attribute_scalar_colors_unit_contract.md`](attribute_scalar_colors_unit_contract.md)
  — #98, scalar coloring retains physical units and requires compatible explicit ranges across Python and canvas paths.
- [`review_python_ecosystem_policy_adoption.md`](review_python_ecosystem_policy_adoption.md)
  — #110, support-library boundaries and published developer-tool integration are adopted with scoped source and hosted evidence.

- [`emitted_smonitor_codes_lack_templates.md`](emitted_smonitor_codes_lack_templates.md)
  — #107, all 48 diagnostic codes have templates; real emission passes five profiles, and the guard now catches missing messages.
- [`public_api_reference_stale_entries_and_cold_imports.md`](public_api_reference_stale_entries_and_cold_imports.md)
  — #117, cold scene imports and the public reference resolve; strict Sphinx and the full canonical Python suite pass.
- [`python_pocket_blob_rejects_documented_multi_iso_options.md`](python_pocket_blob_rejects_documented_multi_iso_options.md)
  — the public Python multi-iso call reached `main` and the 0.23.4 release;
  its public-manager guard and notebook execution passed.
- [`hosted_ci_has_never_passed.md`](hosted_ci_has_never_passed.md)
  — the public MolSysMT/Viewer pair removed the solver barrier; hosted CI 7/7,
  core E2E 34/34 and documentation notebooks then passed on `main`.
- [`public_noarch_promotion_succeeds_but_final_verifier_exits_one.md`](public_noarch_promotion_succeeds_but_final_verifier_exits_one.md)
  — an exact public file can now be checked through a rerunnable read-only workflow;
  verification never repeats a successful promotion.
- [`python_wheel_can_ship_a_stale_viewer_runtime.md`](python_wheel_can_ship_a_stale_viewer_runtime.md)
  — the 0.23.4 wheel preflight now checks its Python metadata and compiled JS
  runtime together before Conda rebuilds the bundle.
- [`npm_publisher_runs_twice_for_one_version.md`](npm_publisher_runs_twice_for_one_version.md)
  — the 0.23.4 tag published npm successfully, then the GitHub Release
  redundantly tried the immutable version again; tag push is now the sole
  automatic npm trigger.
- [`docs_lite_views_pinned_to_unpublished_npm_version.md`](docs_lite_views_pinned_to_unpublished_npm_version.md)
- [`standalone_export_mutates_live_widget_state.md`](standalone_export_mutates_live_widget_state.md)
- [`tight_initial_camera_framing_for_exported_views.md`](tight_initial_camera_framing_for_exported_views.md)
  — closed without a change: the framing was measured and found correct.
- [`dark_light_theme_synchronization_and_transparent_canvas.md`](dark_light_theme_synchronization_and_transparent_canvas.md)
  — delivered as `export.html(background=...)`; the adopter chose `"transparent"`.
- [`camera_zoom_out_blocked_after_scene_replay.md`](camera_zoom_out_blocked_after_scene_replay.md)
  — Contract S9. Fixed. The accepted upstream report is preserved in
  [`report_molstar_empty_scene_camera_bounds.md`](report_molstar_empty_scene_camera_bounds.md).
- [`unbounded_alias_dependencies_can_break_import.md`](unbounded_alias_dependencies_can_break_import.md)
  — an unbounded `argdigest` / `molsysmt` pair could make `import molsysviewer` fail
  outright. Closed by version floors held together as one contract; the alias source is
  now MolSysMT's public provider.

Completed work, kept for the reasoning:

- [`full_pr_ci_can_be_skipped_and_direct_push_debt_is_unchecked.md`](full_pr_ci_can_be_skipped_and_direct_push_debt_is_unchecked.md)
  — #116, full PR gates and administrator-preserving branch protection verified; actual nightly CI and core E2E recovery execute successfully.

- [`audit_dependency_floors_and_source_pins.md`](audit_dependency_floors_and_source_pins.md)
  — #106, read-only canonical dependency audit covers recipes, environments and controlled source installs before packaging and CI consumers.
- [`recheck_latest_conda_forge_qt_before_1_0.md`](recheck_latest_conda_forge_qt_before_1_0.md)
  — superseded by the 2026-09-28 scope decision: Qt-host certification is
  deferred to [#113](https://github.com/uibcdf/molsysviewer/issues/113), outside
  the core 1.0 gate.

- [`first_read_comprehension_gaps_2026_08.md`](first_read_comprehension_gaps_2026_08.md)
  — the README quick start now leads with an executable reproducibility loop;
  the first-read findings and positioning decision closed in #40.
- [`embedding_views_in_external_documentation.md`](embedding_views_in_external_documentation.md)
  — how a third party publishes views on their own website. Every step closed;
  the port to MolSysMT was done by MolSysMT.
- [`molsysmt_embedding_feedback_and_transparent_adapter_pattern.md`](molsysmt_embedding_feedback_and_transparent_adapter_pattern.md)
  and [`molsysmt_adoption_response_2026_08.md`](molsysmt_adoption_response_2026_08.md)
  — the first external adopter's report and our reply.
- [`system_panel_hierarchy_summary.md`](system_panel_hierarchy_summary.md)
- [`lazy_json_fallback_payload.md`](lazy_json_fallback_payload.md)
  — implemented, validated and measured; only its header said otherwise.
- [`zero_copy_visual_rendering.md`](zero_copy_visual_rendering.md)
  — pre-D4 feasibility analysis superseded by the implemented data plane and
  the measured post-1.0 performance strategy.
- [`whole_representation_succession_semantics.md`](whole_representation_succession_semantics.md)
  — audited: the whole's representation succeeds, it never accumulates. The rule
  is now Contract S10.
- [`scene_object_owner_field.md`](scene_object_owner_field.md)
  — creator attribution: `view.attributed_to(owner)` records what made an object and
  never restricts what the user may do to it.
- [`opt_in_hover_telemetry.md`](opt_in_hover_telemetry.md)
  — hover transport is off until something listens, and `hover_target` reports
  `telemetry_disabled` rather than a plausible empty target.
- [`exported_page_self_declaration.md`](exported_page_self_declaration.md)
  — an exported page declares the version that produced its scene, and the Studio says
  when there is no Python behind it.
- [`documentation_execution_in_ci.md`](documentation_execution_in_ci.md)
  — done 2026-08-06. Read for the correction: the trigger is a change in the library, not
  in the notebooks, so the workflow runs with `--force` and consults no run mark.
- [`import_state_replays_region_indices_instead_of_its_recipe.md`](import_state_replays_region_indices_instead_of_its_recipe.md)
  — a region is its recipe (Contract R), but import restored the atoms the recipe had
  selected on the *other* system. Read for what was refuted: refusing an import when the
  atom counts differ is both too strict and too weak.
- [`focus_overlay_survives_a_save_only_if_named.md`](focus_overlay_survives_a_save_only_if_named.md)
  — one pattern was answering two questions: does the user manage this region, and does it
  outlive the operation that made it. Read for why splitting a predicate beat loosening it.
- [`what_save_state_promises.md`](what_save_state_promises.md)
  — the proposal that became #38's four slices. Read for the five open decisions and what
  each was answered with: notably that binding a state to its structure meant re-resolving
  onto a different one, not refusing it.
- [`bioassembly_copies_lose_their_chain_hierarchy.md`](bioassembly_copies_lose_their_chain_hierarchy.md)
  — 60 copies of a capsid drew their waters and one protein. Read for what was refuted:
  there was no per-chain ceiling, and contiguity does not save a repeated label —
  Mol* groups by the value it finds.
- [`exported_view_background_not_transparent_when_loaded_dark.md`](exported_view_background_not_transparent_when_loaded_dark.md)
  — a transparent view showed white on a dark page. Read for the elimination: six
  mechanisms refuted by measurement, and the one that mattered was outside both documents —
  a missing `color-scheme` letting the browser's white base canvas show through.
- [`reuse_attribute_availability_within_one_scene_summary_synchronization.md`](reuse_attribute_availability_within_one_scene_summary_synchronization.md)
  — one synchronization asked the molecular system twice for the same attribute inventory;
  removing the second traversal took `regions.add` from 46.6 ms to 26.8 ms. Read for why
  the value is passed rather than cached.
- [`camera_focus_on_object_and_the_units_of_its_arguments.md`](camera_focus_on_object_and_the_units_of_its_arguments.md)
  — a public camera method that raised with its own default. Read for how one argument name
  came to carry three readings of its unit, and why the tempting fix would have hidden the
  factor of ten instead of removing it.
- [`capability_audit_advertises_removed_methods.md`](capability_audit_advertises_removed_methods.md)
  — the generated capability audit named three public methods that the 0.22 simplification
  had removed. Read for why a guard asking "does this prefix match anything" passes for the
  worst of the three: `view.get` was absorbing ten unrelated `view.get_*` event accessors
  into a row attributed to MolSysMT, inflating it from 7 public callables to 17.
- [`xdist_controller_aborts_under_twelve_workers.md`](xdist_controller_aborts_under_twelve_workers.md)
  — half of all `-n 12` runs died with `KeyError: <WorkerController gwN>`. Read for the two
  wrong turns: the warning classes were rejected correctly in the first pass and the real
  cause was the *import* that looking one up triggers, and three clean plain runs almost
  produced a false report against our own pytest plugin.
- [`evidence_a_stable_capability_has_not_earned.md`](evidence_a_stable_capability_has_not_earned.md)
  — four capabilities declared an evidence level nothing had observed. Read for the
  criterion that was unmet without being visible: the reason two of them deserved `stable`
  was written in the generator's source, where a reader of the generated audit never meets
  it.
- [`headless_chrome_hangs_on_any_exported_page.md`](headless_chrome_hangs_on_any_exported_page.md)
  — **withdrawn, not resolved**: the browser on that machine still will not navigate to
  `http://` from the command line, and nothing here can reach it. Read for the two
  refuted passes rather than the outcome. The first blamed disk pressure with sound
  reasoning and never checked it against the 5.1 MB Chrome actually writes; the second
  established what the defect is — the server records no request at all — without
  establishing why CDP-driven navigation to the same URL takes 0.2 s.
- [`consolidate_quantity_digesters_on_pyunitwizard_canonical_paths.md`](consolidate_quantity_digesters_on_pyunitwizard_canonical_paths.md)
  — the `[L]` consolidation, done in `a785b1bf`. Read for the audit at the end: the wider
  scope it declared — box, time, energy, dimensionless vectors — came to nothing a
  migration could fix, and the assumption it had flagged as an assumption did not hold.
  What was live went to [#86](https://github.com/uibcdf/molsysviewer/issues/86).
- [`duration_lets_pint_errors_out_of_the_public_api.md`](duration_lets_pint_errors_out_of_the_public_api.md)
  — pint's `UndefinedUnitError` reaching callers of twelve public methods. Read for what
  filing one leak found: `"250"` was parsing as 250 **radians** and `True` as one
  millisecond, and the fix was a shared boundary taking a dimensionality rather than a
  patch on one digester.

- [`adopt_resumable_zenodo_verification.md`](adopt_resumable_zenodo_verification.md)
  — the pinned common provider now supplies exact-tag and scheduled complete discovery, with truthful delayed states and a publication-anchored deadline.

## Final design review — 2026-09-30

- [partial_coordinate_edits_leave_derived_state_stale.md](partial_coordinate_edits_leave_derived_state_stale.md) — #118: Coordinate edits validate their complete atom/frame batch before mutation, invalidate named scientific interaction coverage only on edited structures, clear dependent caches/history and refresh the lazy molecular projection.
- [view_transformations_lose_scene_state.md](view_transformations_lose_scene_state.md) — #119: Copy, extraction and merge now share canonical scene-state transfer.
- [stale_scene_handles_mutate_replacements.md](stale_scene_handles_mutate_replacements.md) — #120: Handles are checked against the exact registered object lifetime before mutation and history staging.
- [scene_queries_expose_mutable_records.md](scene_queries_expose_mutable_records.md) — #121: Scene records now detach nested data for Shapes, Annotations, Measurements and Selections.
- [dict_mutations_bypass_scene_lifecycle.md](dict_mutations_bypass_scene_lifecycle.md) — #122: Region and layer managers retain dictionary reads but reject assignment, deletion, update, pop, popitem, setdefault and in-place union.
- [rejected_scene_operations_erase_redo.md](rejected_scene_operations_erase_redo.md) — #123: History stages a pre-operation snapshot and commits it only after a successful scene mutation.
- [global_scene_inspection_omits_interactions.md](global_scene_inspection_omits_interactions.md) — #124: Global scene summary and dictionary/dataframe/styler inspection now include typed Interactions rows, their named-analysis reference, layer and effective visibility.
- [public_entrypoints_lack_uniform_digestion.md](public_entrypoints_lack_uniform_digestion.md) — #125: Annotation creation is implemented only as view.annotations.add with the full named signature; add_annotation is removed.

## Public persistence — 2026-10-01

- [session_scene_rejection_replaces_destination.md](session_scene_rejection_replaces_destination.md) — #127: Invalid session scenes are restored on an isolated view before replacing an existing destination; rejection preserves open work and closes temporary widgets without copying the incoming trajectory.

## Public HTML export — 2026-10-01

- [noninline_html_exports_omit_scene.md](noninline_html_exports_omit_scene.md) — #128: Shared non-inline HTML exports retain the canonical scene in a versioned sidecar with an escaped URL, ownership protection and validated browser loading.
- [exported_html_reports_ready_before_scene_restoration.md](exported_html_reports_ready_before_scene_restoration.md) — #129: HTML readiness follows successful complete scene restoration and a new Mol* draw; failed restoration exposes an error.
- [exported_html_omits_studio_summaries.md](exported_html_omits_studio_summaries.md) — #130: Static export includes the authoritative Studio summaries without duplicate scene operations, preserving valid controls and the running-session explanation.

## Installed test imports — 2026-10-01

- [installed_tests_cannot_import_edit_helpers.md](installed_tests_cannot_import_edit_helpers.md) — #131: Package-qualified edit helpers and conftest imports support isolated installed-wheel collection and ordinary development collection; the guard rejects restored bare imports.

## Release gate evidence — 2026-10-01

- [release_gate_conflates_staging_evidence_with_strict_1_0_requirements.md](release_gate_conflates_staging_evidence_with_strict_1_0_requirements.md) — #103: Candidate-bound staging, public installed-pair and hosted core E2E checks independently verify runs, immutable files and environment artifacts; pre-1.0 exceptions remain nonzero and cannot clear 1.0.
- [conda_promotion_gate_omits_current_matrix_and_windows.md](conda_promotion_gate_omits_current_matrix_and_windows.md) — #134: Exact-file promotion requires current four-platform pair coverage and a successful Windows launcher run bound to the candidate commit, version, build and SHA-256.
- [adopt_shared_public_conda_verifier.md](adopt_shared_public_conda_verifier.md) — #133: Both workflows call the pinned shared public verifier and retain independent evidence; its hosted call passes, local candidate/promotion tools remain compatible, and the Windows launcher defect stays tracked under #101.

- [dependency_audit_mistakes_evidence_actions_for_source_checkouts.md](dependency_audit_mistakes_evidence_actions_for_source_checkouts.md) — #136: evidence-action repository inputs no longer become source checkouts; undeclared and duplicate actual checkouts remain rejected.

## Scientific loading follow-up — 2026-10-04

- [mixed_partial_hierarchy_load_breaks_scene_state.md](mixed_partial_hierarchy_load_breaks_scene_state.md) — #157: Detached load candidates validate public scene identity before commit; rejected malformed or mixed partial-hierarchy systems preserve the existing scene, sources, history and analyses.

## Studio review — 2026-10-09

- [studio_export_delivery.md](studio_export_delivery.md) — #181: PNG summary now follows the actual renderer buffer and scale; figure_background carries the real recipe background.
- [studio_keyboard_access.md](studio_keyboard_access.md) — #182: Shared controls use native buttons, labels, checkboxes and switches, with accessible names and visible focus.
- [studio_floating_geometry.md](studio_floating_geometry.md) — #183: FloatingPanelShell retains floating bounds on dock/float and clamps them on host resize instead of recentering.
- [studio_compact_navigation.md](studio_compact_navigation.md) — #184: The reusable CompactPanelNavigation owner replaces the sidebar below 480 px of card body width.
- [studio_interactions_presentation.md](studio_interactions_presentation.md) — #185: Saved sets precede the collapsed new-set form; optional visual identifiers and raw metadata use disclosures.
- [retire_molsysmt_addon.md](retire_molsysmt_addon.md) — #186: Automatic discovery skips the legacy MolSysMT entry point before import; explicit namespace/module registration refuses it with the native route.
- [studio_truthful_copy.md](studio_truthful_copy.md) — #187: Studio descriptions now name the available Layers visibility, PNG/HTML exports and controls visibility settings.
- [studio_browser_guards.md](studio_browser_guards.md) — #188: The controls guard waits for actual molecular drawing before sampling the startup transition and retains an intermediate-opacity assertion for the whole group.

## Studio refinement — 2026-10-10
- [studio_shape_anchor_geometry.md](studio_shape_anchor_geometry.md) — #190: Visible-structure geometric centers and explicit quantities replace the broken atom-anchored arrow/link route.
- [studio_shape_creation_feedback.md](studio_shape_creation_feedback.md) — #191: Validated prerequisites and correlated results preserve failed creation drafts; Shapes receives canonical selections.
- [studio_shape_catalog_examples.md](studio_shape_catalog_examples.md) — #192: Nine catalogue snippets execute through real public digested APIs with explicit units.
- [studio_secondary_editor_drafts.md](studio_secondary_editor_drafts.md) — #193: Secondary drafts, caret and creation names survive updates; missing targets prune hidden editors before Undo.
- [studio_secondary_copy_and_names.md](studio_secondary_copy_and_names.md) — #194: Secondary actions use Annotation and Add-ons manager; native fields and icon actions carry accessible names.
- [studio_saved_list_search.md](studio_saved_list_search.md) — #195: Reusable local search covers all saved domains, stored analyses and the addon manager without scene actions.
- [studio_marked_batch_actions.md](studio_marked_batch_actions.md) — #196: Validated marked batches provide confirmation, rollback and one-step Undo while preserving analyses and ungrouped members.
- [studio_creation_disclosures.md](studio_creation_disclosures.md) — #197: Native creation/advanced disclosures retain deliberate choices and adapt initial defaults to saved items.
- [studio_annotation_stale_restore_refs.md](studio_annotation_stale_restore_refs.md) — #199: Annotation cleanup checks current transforms sequentially; real Undo restores annotation cells without stale-ref errors.

## Studio final review — 2026-10-10

- [studio_creation_acknowledgement.md](studio_creation_acknowledgement.md) — #201: Correlated creation retains drafts on failure; initial layer members share validated atomic creation and one Undo.
- [studio_region_creation_draft.md](studio_region_creation_draft.md) — #202: The new-region name survives unfocused and hidden canonical repaints; Escape clears the draft.
- [studio_annotation_coordinate_validation.md](studio_annotation_coordinate_validation.md) — #203: Missing/nonfinite coordinate anchors are rejected; explicit zero and nm units remain valid across session policies.
- [studio_analysis_deletion_confirmation.md](studio_analysis_deletion_confirmation.md) — #204: Named scientific deletion asks for confirmation, preserves data on cancellation and reports history loss explicitly.
- [studio_catalogue_utf8_decoding.md](studio_catalogue_utf8_decoding.md) — #205: Executable catalogue guards read TypeScript explicitly as UTF-8 instead of Windows cp1252; new hosted Windows qualification remains pending.

- [studio_atomic_replacement.md](studio_atomic_replacement.md) — #206: Region/selection replacement uses one request and one history boundary, restoring complete scene metadata on rollback and Undo/Redo.
- [studio_remaining_creation_feedback.md](studio_remaining_creation_feedback.md) — #207: Region/selection and addon registration drafts remain pending until their own reply; failures retain retryable values.
- [studio_export_backend_state.md](studio_export_backend_state.md) — #208: Exported Studio projects truthful loaded state and exits unsupported creation with a retained draft and explicit backend feedback.

- [empty_dynamic_region_macos_restore.md](empty_dynamic_region_macos_restore.md) — #189: The 25 ms fallback froze empty membership; restoration now retains that static recipe snapshot and isolation, with deterministic real-coordinate guards.

- [Hidden controls keyboard focus](hidden_controls_keyboard_focus.md) — #209 confirms focus after CSS reversal and skips hidden trajectory buttons; Enter/Space, fullscreen, static scene and popup guards pass.

- [Studio PNG download source pair](studio_png_download_source_pair.md) — #198 separates measured render completion from file delivery, retaining full-quality PNG/alpha and held-click guards; exact-source Linux core passes 43/43.

## Public API closure — 2026-10-10

- [Empty factory selection](empty_factory_selection.md) — #210 resolves selection through Whole and warns before hiding an empty result.
- [Annotation arguments](annotation_arguments.md) — #211 honors syntax and refuses unsupported kinds before mutation.
- [Scene object ownership](scene_object_view_ownership.md) — #212 rejects foreign or retired handles before membership and boolean operations.
- [Object focus contract](object_focus_contract.md) — #213 aligns annotation/interaction focus with camera dispatch and guards lifetime and units.
- [Saved selection annotation scope](saved_selection_annotation_scope.md) — #214 labels exact saved atoms across partial and multiple groups.
- [Measurement bypass](measurement_add_bypass.md) — #215 forwards validated constructor inputs without re-enabling digestion.
- [Scene identity assignment](scene_identity_assignment.md) — #216 protects identity fields and validates region rename collisions.
- [Scene handle API parity](scene_handle_api_parity.md) — #217 adds detached inspection, annotation editing, region rename vocabulary and explicit sphere anchors.

- [Canvas popup controls parity](canvas_popup_controls_parity.md) — #232 binds the notebook runtime, shares initial controls/styles/keys and preferences, preserves Studio popout and reconciles trajectory steps once; real widget/export guards and core 43/43 pass.

- [canvas popup camera](canvas_popup_camera.md) — #234: Resolved viewpoints converge in both directions with one automatic motion clock.
- [canvas popup selection membership](canvas_popup_selection_membership.md) — #235: Replacement retains exact atom subsets and fresh subelement loci.
- [canvas popup selection identity](canvas_popup_selection_identity.md) — #236: Portable object identity survives projections/history and resolves native selected markers in each endpoint.
- [canvas popup layout](canvas_popup_layout.md) — #237: Dock/Float and ambient state are symmetric window-local settings; canvas preferences remain shared.
- [canvas popup playback](canvas_popup_playback.md) — #238: One playback clock projects applied frames and final derived geometry; FPS edits preserve playback.
- [annotation callout picking](annotation_callout_picking.md) — #241: Managed callout text is pickable after creation and updates, verified with native GPU hits.
- [annotation pick registry lifecycle](annotation_pick_registry_lifecycle.md) — #243: Annotation replacement unregisters deleted refs and retains only live registry entries.
- [Qt initial load policy](qt_initial_load_policy.md) — #274 shares factory loading semantics with Qt, preserving the full system for visual selections.
- [Qt live array references](qt_live_array_reference.md) — #275 negotiates the real lazy binary path, preserves raw payload identity and checks actual Qt delivery.
- [Production TypeScript coverage](js_coverage_report_is_empty.md) — #290 restores measured source coverage, rejects invalid reports and verifies hosted LCOV against the local result.

- [Managed edit selection confirmation](managed_edit_selection_confirmation.md) — #302 permits host selection revalidation only during synchronized edit preparation, preserving mutation/pending guards.
- [Addon workspace entry and order](addon_workspace_entry_and_order.md) — #303 honors provider navigation order and initial panel while retaining user choices.
- [Numeric region selection recovery](numeric_region_selection_recovery.md) — #307 retains numeric selectors and repeated state/session exports without changing membership or transferred recipes.
- [Signed dihedral measurements](signed_dihedral_measurements.md) — #309 aligns Python torsion signs with independent coordinates, MolSysMT and the canvas, including legacy recovery.
- [Measurement coordinate cache](measurement_coordinate_cache.md) — #310 repairs affected live values after accepted coordinate edits without retaining stale numbers.
- [Measurement effective positions](measurement_effective_positions.md) — #311 returns one effective position per endpoint and focuses every population in the visible structure.
- [Player measurement summaries](player_measurement_summaries.md) — #312 projects current numerical measures on accepted navigation, including detached Studio.

- [Centroid measurement rendering](centroid_measurement_rendering.md) — #308 aligns arithmetic-centroid geometry and passes real Mol* compiler/complete core receiving.
- [Measurement reference lifecycle](measurement_reference_lifecycle.md) — #313 removes physical nodes before losing their deletion refs; native and centroid hide/show/delete/history guards pass.

- [DataCard lifecycle and keyboard access](datacard_lifecycle_bounds_and_keyboard.md) — #345 receives popup recovery, literal titles, host bounds, native structure navigation and owned-resource disposal.

- [saved_camera_lags_live_notebook.md](saved_camera_lags_live_notebook.md) — #319 delivers negotiated coherent live scene capture, guarded moving/background refusal/recovery and compatible synchronous saving; final installed/human gates remain separate.

- [`figure_observation_provenance_pre_1_0.md`](figure_observation_provenance_pre_1_0.md) — Delivers B4 historical figure context in core and producer PR #702 with guarded persistence, units and real-host receiving.

- [`browser_benchmark_even_medians.md`](browser_benchmark_even_medians.md) — Corrects four benchmark median helpers and guards them against independent exact-rational references; original timings stay preserved.

- [Movie recipe value isolation](movie_recipe_value_isolation.md) — #355 detaches camera and visibility data at the v1 Movie inspection/import boundaries, without changing signatures or schema.

- [Independent result presentation](independent_result_view_presentation.md) — #301 receives independent notebook and native result windows, ownership and retry.
- [Declared pending readers](read_only_addon_panel_actions.md) — #304 receives declared mounted readers while the old scene stays inert.
- [Conditional result replacement](conditional_result_replacement.md) — #306 receives atomic source identity and revision checks without overwriting intervening work.

- [Curated representation parameters](curated_representation_parameter_digestion.md) — #357 validates advertised renderer options before mutation and receives real native forwarding.
- [Movie camera guard precondition](movie_baseline_camera_guard_precondition.md) — #361 uses the production snapshot authority after a native queued-reset adverse control, preserving exact capture assertions.
- [Consolidated Jupyter capture](jupyter_capture_receiving_recurrence.md) — #344 receives follower presentation and contended scientific-query handoffs through complete actual-Jupyter captures, cancellation and deadlines.
- [E2E Movie inventory](e2e_movie_inventory_guard.md) — #373 restores the deliberately frozen count while preserving exact source/build/runner equality.
- [Auxiliary Mol* probe origin](molstar_auxiliary_probe_origin.md) — #374 makes native comparisons require an explicit provider and corrects the two withdrawn baseline attributions.
- [Terminal E2E failure exits](e2e_terminal_failure_exit.md) — #375 restores fail-fast catches after existing awaited cleanup in eight entries.
- [Bounded Studio receiving](studio_browser_receiving_partition.md) — #377 retains complete historical coverage through mandatory layout and persistent-capture core entries, received in real Mol*/Python.
- [Pending popup captures](popup_pending_capture_close.md) — #378 retires actual closed popup owners promptly, preserving cancellation, late-reply refusal and the originating canvas.
- [Moving Jupyter fixture budget](jupyter_moving_fixture_deadline_budget.md) — #381 receives two unchanged-default Python captures and all six explicitly delayed scientific captures, with shared contract validation.
- [Panel-only rendering](panel_only_native_loop.md) — #379 keeps the hidden Studio loop stopped through initialization, work-file flows and actual PNG export.
- [Detached Studio PNG](detached_studio_png_uses_empty_canvas.md) — #380 delegates to the associated canvas with exact native pixels, requester isolation and bounded cancellation/closure.
- [Native image readiness](native_image_asset_readiness.md) — #382 waits for qualified SMAA uploads before first PNG/Movie rendering, preserving requested quality and cancellation.

- [Actual-Jupyter Movie export field](jupyter_movie_export_field_label.md) — #383 aligns the exact field selector and receives all eight actual-host authoring/export/session/cancellation cases.
- [Additional Movie Studio export-field owner](movie_export_field_additional_owner.md) — #383 also aligns the native receiver, guards both owners and passes the complete Studio scenario with AV1 export/browser playback.
- [Whole-workflow pytest inventory](source_workflow_pytest_inventory.md) — #399 includes the fifth hosted command and its executable rerun override while retaining all per-command guards.
