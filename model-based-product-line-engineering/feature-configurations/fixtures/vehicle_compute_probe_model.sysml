package DE4SDV_VehicleComputeProbe {
    private import PLEML::*;
    private import DE4SDV_ProductLineDerivation::ProductModelProjection;
    private import DE4SDV_PlatformStackFeatureModel::PlatformStackFeatureTree;
    private import DE4SDV_VehicleTargetExecutionEnvironmentFeatureModel::VehicleTargetExecutionEnvironmentFeatureTree;
    private import DE4SDV_VehicleSensingFeatureModel::VehicleSensingFeatureTree;
    private import DE4SDV_VehicleCapabilitiesFeatureModel::VehicleCapabilitiesFeatureTree;

    #featureTree occurrence def <'PL-VEHICLE-COMPUTE-PROBE'> VehicleComputeProbeTree {
        doc /* Test independent operating system choices in one vehicle configuration.
             * The central and zonal roles do not assign software to hardware. */
        #featureTree occurrence <'F-PROBE-CENTRAL'> centralCompute[1] : PlatformStackFeatureTree;
        #featureTree occurrence <'F-PROBE-ZONAL'> zonalCompute[1] : VehicleTargetExecutionEnvironmentFeatureTree;
        #featureTree occurrence <'F-PROBE-SENSING'> sensingBoundary[1] : VehicleSensingFeatureTree;
        #featureTree occurrence <'F-PROBE-CAPABILITIES'> capabilities[1] : VehicleCapabilitiesFeatureTree;
    }

    #featureModel occurrence def VehicleComputeProbeModel {
        @ProductModelProjection {
            packageName = "DE4SDV_SDVPlatformStack";
            ownerName = "SDVPlatformStack";
            label = "platform-stack";
        }
        @ProductModelProjection {
            packageName = "DE4SDV_ExecutionEnvironments";
            ownerName = "VehicleTargetExecutionEnvironment";
            label = "vehicle-target execution-environment";
        }
        #featureTree occurrence vehicleComputeProbeTree : VehicleComputeProbeTree :> featureTrees;
    }
}
