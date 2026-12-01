/*
 * DE4SDV reusable Operational Domain (OD) attribute types.
 *
 * Technology-independent value types aligned with the three top-level
 * categories of ISO 34503 and ASAM OpenODD 1.0.0 (scenery, environmental
 * conditions, and dynamic/subject elements) using SysML v2 ISQ quantities.
 *
 * These types characterize measurable Operational Domain (OD) attributes only;
 * they do not define a product-specific Operational Design Domain (ODD), carry
 * no COVESA VSS signal typing (which starts at Phase 8), and make no safety,
 * SOTIF, or compliance claim.
 */
package DE4SDV_OperationalDomain {
  private import ScalarValues::Boolean;

  enum def RoadwayClass {
    doc /* Scenery road-type classification over which an ODD restricts operation; unknown forces fail-closed handling. */
    motorway;
    dividedHighway;
    ruralRoad;
    urbanStreet;
    offRampOrJunction;
    unknown;
  }

  enum def LaneMarkingState {
    doc /* Scenery lane-marking visibility state relevant to lane-referencing perception; unknown forces fail-closed handling. */
    clear;
    degraded;
    absent;
    unknown;
  }

  enum def OperationalZoneStatus {
    doc /* Spatial-zone containment status relative to an authorized operational corridor or geofence; unknown forces fail-closed handling. */
    insideAuthorizedZone;
    approachingZoneBoundary;
    outsideAuthorizedZone;
    unknown;
  }

  enum def PrecipitationClass {
    doc /* Environmental precipitation intensity classification; unknown forces fail-closed handling. */
    none;
    lightRain;
    moderateRain;
    heavyRain;
    snowOrSleet;
    unknown;
  }

  enum def IlluminationClass {
    doc /* Environmental ambient illumination classification; unknown forces fail-closed handling. */
    daylight;
    twilight;
    night;
    glareOrLowSun;
    unknown;
  }

  enum def PerceptionInputHealth {
    doc /* Subject-vehicle perception stream health state relevant to ODD evaluation; stale or unavailable triggers fail-closed handling. */
    valid;
    degraded;
    occluded;
    stale;
    unavailable;
  }

  enum def ODDComplianceState {
    doc /* Fail-closed runtime compliance state of a CurrentOperationalDomain evaluated against a restrictive OperationalDesignDomain specification. */
    inODD;
    boundaryWarning;
    outOfODD;
    unknownFailClosed;
  }

  item def OperationalDomainSample {
    doc /*
     * One timestamped, technology-independent observation of measurable
     * Operational Domain (OD) attributes across scenery, environmental
     * conditions, and subject-vehicle dynamic state. Quantities use SysML v2
     * ISQ value types with no signal-catalogue coupling; software contract
     * and VSS typing start in Phase 8.
     */
    attribute roadwayClass : RoadwayClass;
    attribute laneMarkingState : LaneMarkingState;
    attribute zoneStatus : OperationalZoneStatus;
    attribute precipitation : PrecipitationClass;
    attribute visibilityRange : ISQ::LengthValue;
    attribute illumination : IlluminationClass;
    attribute egoSpeed : ISQ::SpeedValue;
    attribute perceptionHealth : PerceptionInputHealth;
    attribute sampleTime : ISQ::DurationValue;
    attribute sampleValid : Boolean;
  }
}
