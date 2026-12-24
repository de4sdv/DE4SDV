/*
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12,
 * packages/features/odd/. Baseline record:
 * configuration-management/baselines/bl-odd-001-p11.md.
 * The package body is unchanged. No new run or verdict.
 *
 * DE4SDV Operational Design Domain (ODD) monitoring capability classification
 * model slice.
 *
 * INC-ODD-001, phase 3, adds no characteristic that distinguishes member
 * products. It records no feature candidate and no deferred scope. Core
 * elements are common by default and get no record. The highway corridor ODD
 * specification (HighwayCorridorODD, oddSpecificationInScope) and runtime COD
 * anchor (highwayCurrentOperationalDomain) get none. The increment evaluates
 * one restrictive ODD specification for one configuration. Its framing puts
 * multi-member ODD variability and governed product-line scope admission out
 * of scope (oddProductLineVariabilityOutOfScope). No member product differs
 * by its ODD specification or bounds. The runtime ODD monitor
 * (ODDComplianceMonitorSystem, oddRuntimeMonitorInScope) gets none. Engagement
 * gating, fail-closed compliance tracking, bounded exit triggering and
 * recovery hysteresis are internal behavior of one candidate monitor, not
 * selectable member features. Concrete numeric bounds and fallback selection
 * stay open for phases 5 to 8 (gapODDNumericBoundsAndDeadlinesOpen,
 * gapODDFallbackMechanismOpen). ODD status presentation
 * (ODDStatusPresentation, oddDriverNotificationInScope) gets none. Under ADR
 * 0026, the HMI display is common content of every governed member
 * (driverHMIDisplay, feature hmiDisplay), and this increment changes no
 * feature. How ODD notifications stay distinct from the independent AEBS
 * collision warning stays open (gapODDHmiPresentationBoundaryOpen). The
 * operational context roles (HighwayCorridorEnvironment,
 * EnvironmentalConditionSource, SubjectVehicle, Driver) and untyped phase 2
 * boundary items get none. They are operational context roles and exchanges
 * around one monitor (gapODDObservabilityOracleVsOnboard), not selectable
 * member features. This increment varies nothing of SubjectVehicle or Driver.
 * The reused driver-assistance candidate (DriverAssistanceSystem), Eclipse
 * S-CORE path (SCORECommandAndWarningPath) and AAOS SDV guest
 * (AAOSSDVGuestExecutionDomain) get none. Their driving stack is classified in
 * INC-DRIVING-002. visionPilot, eclipseSCORE and guestAndroidSDV are features
 * of the feature model, and this increment changes no feature. The protected
 * AEBS path (ProtectedAEBSPath) gets none. Vehicle-Target AEBS, the
 * independence of the protected emergency command path and the HMI display
 * stay common to the three governed planned reference members under ADR 0014,
 * ADR 0023 and ADR 0026. This increment leaves the protected AEBS path
 * unaltered (oddAEBSModificationOutOfScope). Highway operational states
 * (HighwayOperationalStates), scenarios (SC-ODD-001 to SC-ODD-006) and startup
 * perception-loss handling (gapODDCameraPathLossCarryover) get none. Phase 5
 * states them as requirements and phase 10 judges them. Deterministic
 * projection (oddProjectionInScope, gapODDOpenODDProjectionContractOpen),
 * measured verdicts (oddVerdictEvidenceInScope) and the verification
 * environment (oddMonitoringVerificationEnvironment) get none. They are phase
 * 10 evidence and System 2 enablers, which the governed scope keeps out of
 * System 1 product variability. The items that phase 0 puts out of scope get
 * none: they are out-of-scope items of the framing.
 */

package DE4SDV_ODDMonitoringCapabilityClassification {
  comment oddMonitoringScopeDecisions about DE4SDV_ODDMonitoringFraming::gapODDProductLineAdmissionOpen
  /*
   * Phase 3 classifies highway ODD specification and runtime ODD monitoring
   * against the governed product-line scope (ADR 0014, ADR 0023 and ADR 0026).
   * It names the scope decisions that stay open beyond this increment. This
   * increment admits nothing; any scope change follows the change control of
   * ADR 0014.
   * - Runtime ODD monitoring admission: no member differs by highway ODD
   *   specification or runtime ODD monitoring in this increment, so neither is
   *   a feature candidate. Whether a future scope decision takes runtime ODD
   *   monitoring as common content of every member or as an optional feature
   *   after INC-ODD-001 is open.
   * - Governed common content: Vehicle-Target AEBS, protected emergency
   *   command path independence and the HMI display stay common to the three
   *   governed planned reference members (ADR 0014, ADR 0023 and ADR 0026).
   *   How driver ODD notifications coexist with the AEBS collision warning
   *   (gapODDHmiPresentationBoundaryOpen) and which bounded fallback governs
   *   exit (gapODDFallbackMechanismOpen) stay open without altering the
   *   protected emergency path.
   * - Later ODD and sensing variability: multi-member ODD comparison (such as
   *   camera-only versus LiDAR-plus-camera envelopes) or selectable ODD
   *   profiles would be product variability outside the governed scope.
   *   Vehicle Platform Integration Mode is the only product variability that
   *   the governed scope admits (standalone, aaosIntegrated, scoreIntegrated).
   *   Whether ODD envelope variability enters the scope as deferred
   *   variability is open.
   * - Feature-model configuration: no feature of the feature model expresses
   *   an ODD specification or runtime ODD monitor. A phase 9 configuration
   *   selects none for them and leaves the feature model unchanged.
   */
}
