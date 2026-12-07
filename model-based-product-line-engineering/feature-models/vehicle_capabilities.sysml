/*
 * PLEML sub-tree for DE4SDV stakeholder vehicle capabilities.
 *
 * This file separates stakeholder-facing vehicle capability options from
 * internal computing-platform and sensing trees under ADR 0029 (decision D5).
 * SDVProductLineFeatureTree composes this tree under capabilities. Common
 * capabilities such as vehicle-target AEBS have no feature.
 */

package DE4SDV_VehicleCapabilitiesFeatureModel {
    private import PLEML::*;
    private import DE4SDV_ProductLineDerivation::UnassignedBindingTime;

    #featureTree occurrence def <'PL-VEHICLE-CAPABILITIES'> VehicleCapabilitiesFeatureTree {
        doc /* Stakeholder-facing vehicle capability options. Common
             * vehicle-target AEBS has no feature. Four deferred options carry
             * UnassignedBindingTime, and the HMI display binds during
             * Development. */

        #feature #UnassignedBindingTime occurrence <'F-CAPABILITY-AEBS-PEDESTRIAN-DETECTION'> pedestrianDetection[0..1] default null {
            doc /* Pedestrian detection for the AEBS: emergency braking
                 * also for pedestrians, not only for vehicles. */
        }
        #feature #UnassignedBindingTime occurrence <'F-CAPABILITY-AEBS-BICYCLE-DETECTION'> bicycleDetection[0..1] default null {
            doc /* Bicycle detection for the AEBS: emergency braking
                 * also for cyclists, not only for vehicles. */
        }
        #feature #UnassignedBindingTime occurrence <'F-CAPABILITY-ADAPTIVE-CRUISE-CONTROL'> adaptiveCruiseControl[0..1] default null {
            doc /* Adaptive cruise control: the vehicle holds a set
                 * speed and a set gap to the vehicle ahead. */
        }
        #feature #UnassignedBindingTime occurrence <'F-CAPABILITY-LANE-KEEP-ASSIST'> laneKeepAssist[0..1] default null {
            doc /* Lane-keep assist: steering support that keeps the
                 * vehicle in its lane. */
        }
        #feature occurrence <'F-CAPABILITY-HMI-DISPLAY'> hmiDisplay[0..1] default null {
            doc /* An HMI display for the driver. It shows the vehicle
                 * speed and gives the collision warning. */
        }
    }
}
