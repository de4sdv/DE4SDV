# Baseline Register

Status: controlled

| Baseline ID | ASELCM system | Scope | Version/tag | Date | Change reference | Evidence |
|---|---|---|---|---|---|---|
| BL-MW-010-P12 | System 1 + System 2 | INC-MW-010 bounded middleware V&V evidence | INC-MW-010@Phase12 | 2026-08-27 | boundedBaselineDecision010 | E-MW-011; E-MW-012; E-MW-013; E-MW-014 |
| BL-MW-011-P12 | System 1 + System 2 | INC-MW-011 Eclipse S-CORE middleware and SOME/IP gateway | INC-MW-011@Phase12 | 2026-11-01 | scoreMiddlewareBaselineDecision011 (`6dad87e1`, PR #462) | INC-MW-011 retained SOME/IP and AEBS visualization runs; open gaps GAP-MW-033–GAP-MW-048 carried explicitly |
| BL-DRIVING-001-P11 | System 1 + System 2 | INC-DRIVING-001 closed-loop driving integration with AutoE2E | INC-DRIVING-001@Phase11 | 2026-11-13 | closedLoopDrivingBaselineDecision (`fe454ef5`, PR #523) | Integration retained as built without evidence of record; draft bench verdicts only; open gaps GAP-DRIVING-001, GAP-DRIVING-003, GAP-DRIVING-006, GAP-DRIVING-007, GAP-DRIVING-009–GAP-DRIVING-013 carried explicitly |
| BL-DRIVING-002-P11 | System 1 + System 2 | INC-DRIVING-002 driver-assistance integration with VisionPilot | INC-DRIVING-002@Phase11 | 2026-11-21 | driverAssistanceBaselineDecision (`0466e920`, PR #558) | Session S1 `20261121T014447Z` (bench `508649ba`); bounded mixed verdicts (`VC-DRIVING-039` pass; `VC-DRIVING-036`/`-037`/`-042` candidate fail; remaining cases inconclusive); open gap GAP-DRIVING-014 carried explicitly |
| BL-EE-001-P11 | System 1 + System 2 | INC-EE-001 zonal vehicle E/E topology and actuation-command routing | INC-EE-001@Phase11 | 2026-11-30 | eeArchitectureBaselineDecision (`4894302a`, PR #605) | Campaign `ee-s2-20261129` (17 virtual-vehicle runs; `VC-EE-001`–`VC-EE-010` bounded pass; 7 open gaps carried explicitly) |

Versioned release notes live under [`releases/`](releases/v0.1.0.md) (`v0.1.0`
release candidate prepared; Program Gate record at
[`../docs/acceptance-decisions/DEC-REL-001-v0.1.0-program-gate.md`](../docs/acceptance-decisions/DEC-REL-001-v0.1.0-program-gate.md)).

## Production releases

A production release deploys one exact `main` commit to the public SysML v2
API, viewer, and Ask viewer ([release steps](../deployment/README.md#release)).
Each one is a System 1 + System 2 baseline. The commit pins the model and the
implementation. Its `sysand-lock.toml` pins the SysML package dependencies. The
owner approval of `sysml-api-production` in the deploy run is the baseline
decision.

Update and verify this table from GitHub Actions metadata with
`python scripts/sync_baseline_register.py --write` (or `--check`).

| Commit | Tag | Deployed | Deploy run | Privileged run | Served semantic authority |
|---|---|---|---|---|---|
| `063c4fb1f2763a366874118f3b78d9841e0d11b4` | `release-2026-10-11` | 2026-10-11 | [38127860329](https://github.com/de4sdv/DE4SDV/actions/runs/38127860329) | [38095581274](https://github.com/de4sdv/DE4SDV/actions/runs/38095581274) | `mab-32da05b896fee9d5a47874e7f305f741` (model-authority bundle; binding `sai-aebefd563fa3f1bd99aebff5a4119eae`) |
| `8c1699f81c584e77fd38e56875ca6f4ce35c865e` | `release-2026-10-15` | 2026-10-15 | [38722880517](https://github.com/de4sdv/DE4SDV/actions/runs/38722880517) | [38695759373](https://github.com/de4sdv/DE4SDV/actions/runs/38695759373) | `sai-7dc1c4830b792757ffe7d9d260fe2ef2` |
| `3cca3eaeb53aedadbf8dc929f2fb3052ef515b5e` | none | 2026-10-20 | [39252675717](https://github.com/de4sdv/DE4SDV/actions/runs/39252675717) | [39227055260](https://github.com/de4sdv/DE4SDV/actions/runs/39227055260) | `sai-feadb34ad784e7ff1409ffaf5cd1feef` |
| `21cdbfede2df90a4e8666bedc02e4b23b8b64efc` | none | 2026-10-21 | [39578322090](https://github.com/de4sdv/DE4SDV/actions/runs/39578322090) | [39542982231](https://github.com/de4sdv/DE4SDV/actions/runs/39542982231) | `sai-0bbb86166f8743f726f159040691191a` |
| `b6212d457913a4758f0d63bdbc206043d8eb65f1` | none | 2026-10-21 | [39662665485](https://github.com/de4sdv/DE4SDV/actions/runs/39662665485) | [39639315800](https://github.com/de4sdv/DE4SDV/actions/runs/39639315800) | `sai-b565a28ff2bae73230941fa090d640ad` |
| `79cc57134396d2abb0c5aae0f9504f8209528fbe` | none | 2026-10-28 | [40635165749](https://github.com/de4sdv/DE4SDV/actions/runs/40635165749) | [40590286453](https://github.com/de4sdv/DE4SDV/actions/runs/40590286453) | `sai-b565a28ff2bae73230941fa090d640ad` |
| `ab551cec7b1de0cdc3c1431aa65709569df75381` | none | 2026-10-29 | [40960001245](https://github.com/de4sdv/DE4SDV/actions/runs/40960001245) | [40931858718](https://github.com/de4sdv/DE4SDV/actions/runs/40931858718) | `sai-65375cec4f530cc796b28d5d770c8420` |
| `fae934ed9d2b25193a682e5277faa36b98853fe5` | none | 2026-10-31 | [41211137045](https://github.com/de4sdv/DE4SDV/actions/runs/41211137045) | [41145804458](https://github.com/de4sdv/DE4SDV/actions/runs/41145804458) | `sai-65375cec4f530cc796b28d5d770c8420` |
| `46ffbdbeadab21cd29f944dc6d5be6c351b24483` | none | 2026-11-02 | [41455683267](https://github.com/de4sdv/DE4SDV/actions/runs/41455683267) | [41424792044](https://github.com/de4sdv/DE4SDV/actions/runs/41424792044) | `sai-e12c578a8ea75d448942f9a2ab661bd2` |
| `4dd2fe9294d0c5548eb5acb3e4e73eaac307693c` | none | 2026-11-02 | [41519080941](https://github.com/de4sdv/DE4SDV/actions/runs/41519080941) | [41500803519](https://github.com/de4sdv/DE4SDV/actions/runs/41500803519) | `sai-e12c578a8ea75d448942f9a2ab661bd2` |
| `9cb92d8fae7d0bf22a1ad96b8286f3d7a1cd40d7` | none | 2026-11-04 | [41775870851](https://github.com/de4sdv/DE4SDV/actions/runs/41775870851) | [41736484152](https://github.com/de4sdv/DE4SDV/actions/runs/41736484152) | `sai-e12c578a8ea75d448942f9a2ab661bd2` |
| `7f9c0aa0639ce1ee900c16ff4459e0ff1dc416ca` | none | 2026-11-06 | [42204075267](https://github.com/de4sdv/DE4SDV/actions/runs/42204075267) | [42130052939](https://github.com/de4sdv/DE4SDV/actions/runs/42130052939) | `sai-e12c578a8ea75d448942f9a2ab661bd2` |
| `cd2809eda2e941e905a43d31e2f724da86875ecf` | none | 2026-11-08 | [42453984301](https://github.com/de4sdv/DE4SDV/actions/runs/42453984301) | [42435496829](https://github.com/de4sdv/DE4SDV/actions/runs/42435496829) | `sai-e12c578a8ea75d448942f9a2ab661bd2` |
| `29750f4662035f16259b87303b504d344445bc1e` | none | 2026-11-21 | [44839472277](https://github.com/de4sdv/DE4SDV/actions/runs/44839472277) | [44597110828](https://github.com/de4sdv/DE4SDV/actions/runs/44597110828) | `sai-e12c578a8ea75d448942f9a2ab661bd2` |
| `65061b20d8f7b113f024326b4101296aee91f4bd` | none | 2026-11-25 | [45529611079](https://github.com/de4sdv/DE4SDV/actions/runs/45529611079) | [45477400395](https://github.com/de4sdv/DE4SDV/actions/runs/45477400395) | `sai-e12c578a8ea75d448942f9a2ab661bd2` |
| `6179b239a596eee2483088467866dfe3d7240692` | none | 2026-11-30 | [46316027821](https://github.com/de4sdv/DE4SDV/actions/runs/46316027821) | [46308973314](https://github.com/de4sdv/DE4SDV/actions/runs/46308973314) | `sai-d9a7f95326ca182112b38ae18b9a73df` |

For `3cca3eae`, `21cdbfed`, `ab551cec`, `46ffbdbe`, `4dd2fe92`, `7f9c0aa0`, and
`65061b20`, the deploy run shows the workflow revision (`32e904ea`, `28fa4e8d`,
`4bcfe628`, `6675877e`, `fd5197ec`, `33e1355f`, `76fa6905`). The deploy job log
(`DEPLOY_SHA` / `Privileged run verified`) names the deployed commit. Five
earlier deploys, from 2026-09-02 to 2026-10-08, are not recorded. Run artifacts
and logs expire after the retention period. The run records stay.

On 2026-11-30, `4894302a7ddb0b40094971f3a6233a4ab1f503ac` (privileged run
[46507597574](https://github.com/de4sdv/DE4SDV/actions/runs/46507597574)) was
deployed to production in run
[46519341881](https://github.com/de4sdv/DE4SDV/actions/runs/46519341881)
(deploy step passed and independent live `verify_public_api.py` passed; the
workflow's verifier step hit a transient `503 warming` race fixed in PR #608).
Because `scripts/sync_baseline_register.py` records only GitHub-green deploy
runs, `4894302a` is noted here rather than appended manually and will be
superseded in the table by the next green deploy.
