/*
 * DE4SDV reusable Operational Domain (OD) and ODD-monitoring value types.
 *
 * Provides:
 * - Technology-independent Operational Domain (OD) attribute value types mapped
 *   coarsely to the three top-level categories of ISO 34503 and ASAM OpenODD
 *   1.0.0 (scenery, environmental conditions, and dynamic elements including
 *   subject vehicle) using SysML v2 ISQ quantities. Coarse enumerations such as
 *   RoadwayClass and PrecipitationClass intentionally compress ISO 34503
 *   sub-hierarchies to the bounded attributes consumed by DE4SDV increments.
 * - COD observation-health and freshness metadata types (PerceptionInputHealth)
 *   paired with OD attributes in OperationalDomainSample for fail-closed
 *   runtime evaluation (internal observability preconditions, not ISO 34503 OD
 *   attributes).
 * - Fail-closed runtime ODD evaluation state (ODDComplianceState) used by
 *   system-level monitoring architectures.
 *
 * This package defines no product-specific Operational Design Domain (ODD),
 * carries no COVESA VSS signal typing (which starts at Phase 8), and makes no
 * safety, SOTIF, or compliance claim.
 */
package DE4SDV_OperationalDomain {
  private import ScalarValues::Boolean;

  enum def RoadwayClass {
    doc /* Coarse DE4SDV scenery road-type classification mapped to ISO 34503 driveable-area and junction categories; unknown forces fail-closed handling. */
    motorway;
    dividedHighway;
    ruralRoad;
    urbanStreet;
    offRampOrJunction;
    unknown;
  }

  enum def LaneMarkingState {
    doc /* Scenery lane-marking visibility state mapped to ISO 34503 lane specification; unknown forces fail-closed handling. */
    clear;
    degraded;
    absent;
    unknown;
  }

  enum def OperationalZoneStatus {
    doc /* Spatial-zone containment status mapped to ISO 34503 geofenced zones relative to an authorized operational corridor; unknown forces fail-closed handling. */
    insideAuthorizedZone;
    approachingZoneBoundary;
    outsideAuthorizedZone;
    unknown;
  }

  enum def PrecipitationClass {
    doc /* Coarse DE4SDV environmental precipitation classification combining ISO 34503 rainfall and snowfall classes; unknown forces fail-closed handling. */
    none;
    lightRain;
    moderateRain;
    heavyRain;
    snowOrSleet;
    unknown;
  }

  enum def IlluminationClass {
    doc /* Environmental ambient illumination classification mapped to ISO 34503 illumination conditions; unknown forces fail-closed handling. */
    daylight;
    twilight;
    night;
    glareOrLowSun;
    unknown;
  }

  enum def PerceptionInputHealth {
    doc /* COD observation-health classification for subject-vehicle perception streams (internal observability precondition, not an ISO 34503 OD attribute); stale or unavailable triggers fail-closed handling. */
    valid;
    degraded;
    occluded;
    stale;
    unavailable;
  }

  enum def ODDComplianceState {
    doc /* Fail-closed runtime evaluation state of a CurrentOperationalDomain against a restrictive ODD specification (system-level monitoring state, not an ISO 34503 OD attribute). */
    inODD;
    boundaryWarning;
    outOfODD;
    unknownFailClosed;
  }

  item def OperationalDomainSample {
    doc /*
     * One timestamped, technology-independent Current Operational Domain (COD)
     * observation sample. It pairs measurable ISO 34503 Operational Domain (OD)
     * attributes with COD observation and observability metadata required for
     * fail-closed evaluation. The OD attributes cover scenery (roadwayClass,
     * laneMarkingState, zoneStatus), environmental conditions (precipitation,
     * visibilityRange, illumination), and dynamic elements / subject vehicle
     * (egoSpeed). The COD metadata fields (perceptionHealth, sampleTime,
     * sampleValid) are not ISO 34503 OD attributes. Quantities use SysML v2
     * ISQ value types with no signal-catalogue coupling; software contract and
     * VSS typing start in Phase 8.
     */
    /* Scenery (ISO 34503) */
    attribute roadwayClass : RoadwayClass;
    attribute laneMarkingState : LaneMarkingState;
    attribute zoneStatus : OperationalZoneStatus;
    /* Environmental conditions (ISO 34503) */
    attribute precipitation : PrecipitationClass;
    attribute visibilityRange : ISQ::LengthValue;
    attribute illumination : IlluminationClass;
    /* Dynamic elements — subject vehicle (ISO 34503) */
    attribute egoSpeed : ISQ::SpeedValue;
    /* COD observation and observability metadata (not ISO 34503 OD attributes) */
    attribute perceptionHealth : PerceptionInputHealth;
    attribute sampleTime : ISQ::DurationValue;
    attribute sampleValid : Boolean;
  }
}
