/*
 * DE4SDV reusable operational-context kernel.
 *
 * This package contains common operational actors, system context, scenarios,
 * and ODD specification records used across SDV feature increments.
 */

package DE4SDV_OperationalContext {
  doc ValidationScenarioOntologyDefinition /* A scenario used to assess stakeholder fitness for intended use. */
  comment about ValidationScenarioOntologyDefinition /* Native Scenario occurrences and bounded validation outcomes remain the representation.
   * ValidationPlanningScenario is planning only; no native validation-case keyword or
   * fitness-for-use verdict is invented. */

  part def SystemContext {
    doc /* Context containing the system actors, the system of interest, and their relationships. */
    part actors[*];
    part systemOfInterest;
  }

  part def SubjectVehicle {
    doc /* Vehicle or member-product instance whose behavior is under consideration in an operational slice. */
  }

  part def Driver {
    doc /* Human driver or driver role interacting with the subject vehicle. */
  }

  part def RoadEnvironment {
    doc /* Road, lane, traffic, and environmental context relevant to an operational scenario. */
  }

  part def OperationalTarget {
    doc /* External target or object relevant to an operational scenario. */
  }

  part def VehicleTarget :> OperationalTarget {
    doc /* Vehicle target relevant to ADAS/automated-driving operational scenarios. */
  }

  occurrence def Scenario {
    doc /* A bounded operational, validation, test, or threat situation used to reason about behavior and evidence. */
  }

  item def OperationalDesignDomain {
    doc /* System-specific operating-condition subset of an Operational Domain within which a System 1 capability or product is designed to function. It holds the declarative ODDAttributeConstraint bounds of its ODD specification. It is distinct from the GfSE SAF Operational Domain grid row and from runtime verification or compliance claims. */
  }

  item def ODDAttributeConstraint {
    doc /* One declarative operating-condition bound within an ODD specification over a measurable Operational Domain attribute, stating its observability source and exit-handling strategy without claiming runtime satisfaction. */
  }

  item def CurrentOperationalDomain {
    doc /* Runtime observed state of measurable Operational Domain attributes at a given time and location (COD). It is evaluated against an ODD specification rather than assumed from design-time intent. */
  }
}
