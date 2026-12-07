/*
 * PLEML sub-tree for the DE4SDV vehicle sensing boundary.
 *
 * This file defines the configurable perception-sensor variability of System 1
 * vehicles under ADR 0029 (decision D5). Motion sensors are common core content
 * and have no feature. SDVProductLineFeatureTree composes this tree under
 * sensingBoundary, and PlatformStackFeatureTree references its camera feature
 * through cross-tree requires constraints (C012 and C014).
 */

package DE4SDV_VehicleSensingFeatureModel {
    private import PLEML::*;

    #featureTree occurrence def <'PL-VEHICLE-SENSING'> VehicleSensingFeatureTree {
        doc /* Configurable perception sensors at the vehicle sensing boundary.
             * Motion sensors are common content and have no feature. Every
             * feature keeps the PLEML Development binding time. */

        #feature occurrence <'F-SENSING-PERCEPTION'> perceptionSensors[1..*] {
            doc /* The sensors that perceive the surroundings of the
                 * vehicle: one kind or more. */
        }
        #feature occurrence <'F-SENSING-PERCEPTION-LIDAR'> lidar[0..1] :> perceptionSensors default null {
            doc /* LiDAR: laser sensors that measure the distance to
                 * the objects around the vehicle. */
        }
        #feature occurrence <'F-SENSING-PERCEPTION-RADAR'> radar[0..1] :> perceptionSensors default null {
            doc /* Radar: radio sensors that measure the distance and
                 * the speed of the objects around the vehicle. */
        }
        #feature occurrence <'F-SENSING-PERCEPTION-CAMERA'> camera[0..1] :> perceptionSensors default null {
            doc /* Cameras: image sensors that see the surroundings of
                 * the vehicle. */
        }
    }
}
