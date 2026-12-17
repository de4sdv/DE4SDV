package DE4SDV_CentralLinuxZonalZephyrProbe {
    private import PLEML::*;
    private import DE4SDV_VehicleComputeProbe::VehicleComputeProbeTree;

    #featureConfiguration occurrence centralLinuxZonalZephyrProbe : VehicleComputeProbeTree :> featureConfigurations {
        doc /* Combine the S-CORE reference with a candidate zonal environment.
             * The vehicle runtime family remains deferred even when the central stack matches an admitted alternative. */
        #feature occurrence :>> centralCompute[1] {
            #feature occurrence :>> vehicleApplication[1] = (autoware);
            #feature occurrence :>> autoware[1];
            #feature occurrence :>> middleware[1] = (eclipseSCORE);
            #feature occurrence :>> eclipseSCORE[1];
            #feature occurrence :>> operatingSystem[1] = (linux);
            #feature occurrence :>> linux[1];
            #feature occurrence :>> hypervisor[1] = (kvm);
            #feature occurrence :>> kvm[1];
            #feature occurrence :>> guestOperatingSystem[1] = (guestAndroid);
            #feature occurrence :>> guestAndroid[1];
            #feature occurrence :>> guestMiddleware[1] = (guestAndroidSDV);
            #feature occurrence :>> guestAndroidSDV[1];
        }
        #feature occurrence :>> zonalCompute[1] {
            #feature occurrence :>> environment[1] {
                #feature occurrence :>> computeNode[1] = (nxpVehicleCompute);
                #feature occurrence :>> nxpVehicleCompute[1];
                #feature occurrence :>> operatingSystem[1] = (zephyr);
                #feature occurrence :>> zephyr[1];
                #feature occurrence :>> executionRuntime[1] = (nativeZephyr);
                #feature occurrence :>> nativeZephyr[1];
            }
        }
        #feature occurrence :>> sensingBoundary[1] {
            #feature occurrence :>> perceptionSensors[1..*] = (lidar, camera);
            #feature occurrence :>> lidar[1];
            #feature occurrence :>> camera[1];
        }
        #feature occurrence :>> capabilities[1] {
            #feature occurrence :>> pedestrianDetection[0];
            #feature occurrence :>> bicycleDetection[0];
            #feature occurrence :>> adaptiveCruiseControl[0];
            #feature occurrence :>> laneKeepAssist[0];
            #feature occurrence :>> hmiDisplay[1];
        }
    }
}
