/*
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12,
 * packages/features/odd/. Baseline record:
 * configuration-management/baselines/bl-odd-001-p11.md.
 * No new run or verdict.
 *
 * DE4SDV Operational Design Domain (ODD) monitoring capability classification
 * model slice.
 *
 * The highway specification (HighwayCorridorODD) and observed conditions
 * (highwayCurrentOperationalDomain) describe one corridor. The monitor
 * (ODDComplianceMonitorSystem) checks engagement, fail-closed withdrawal
 * and recovery, not selectable features.
 * The context roles (HighwayCorridorEnvironment, EnvironmentalConditionSource,
 * SubjectVehicle, Driver) and their exchanges do not vary by member.
 * The source boundary (gapODDObservabilityOracleVsOnboard) distinguishes
 * external observations from onboard inputs.
 * The candidate uses DriverAssistanceSystem (visionPilot),
 * SCORECommandAndWarningPath (eclipseSCORE) and AAOSSDVGuestExecutionDomain
 * (guestAndroidSDV). The notification role (ODDStatusPresentation) uses the
 * common display (hmiDisplay) without changing ProtectedAEBSPath.
 * The operational states (HighwayOperationalStates), scenarios (SC-ODD-001 to
 * SC-ODD-006) and startup perception loss describe behavior, not product choices.
 * Projection scripts, verdicts and the bench
 * (oddMonitoringVerificationEnvironment) belong to System 2, outside vehicle
 * variability.
 */

package DE4SDV_ODDMonitoringCapabilityClassification {
  comment oddMonitoringScopeDecisions about DE4SDV_ODDMonitoringSystem::gapODDProductLineAdmissionOpen
  /*
   * - Runtime ODD monitoring admission: no planned member differs by highway
   *   ODD specification or runtime monitor. Neither is a feature candidate.
   *   A decision under ADR 0014 on common or optional monitoring is open.
   * - Governed common content: Vehicle-Target AEBS, protected emergency
   *   command path independence and the HMI display stay common to the three
   *   planned reference members under ADR 0014, ADR 0023 and ADR 0026.
   *   The exit trigger and ODD notification do not replace emergency braking
   *   or its collision warning.
   * - Later ODD and sensing variability: the governed scope varies only
   *   Vehicle Platform Integration Mode (standalone, aaosIntegrated,
   *   scoreIntegrated). A decision on selectable profiles or separate
   *   envelopes for camera-only and LiDAR-plus-camera sensing is open.
   * - Feature-model configuration: no feature selects the highway
   *   specification or runtime monitor. The candidate reuses the driving
   *   stack and leaves the feature model unchanged.
   */
}
