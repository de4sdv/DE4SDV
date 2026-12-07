/*
 * PLEML sub-tree for the DE4SDV technical computing platform stack.
 *
 * This file holds the internal technical platform variability of one SoC under
 * ADR 0029 (decision D5): main-side application, middleware, operating system,
 * hypervisor, and guest-side execution domain. SDVProductLineFeatureTree
 * composes this tree under platformStack. Cross-tree requires constraints C012
 * and C014 link AutoE2E and VisionPilot to VehicleSensingFeatureTree::camera.
 */

package DE4SDV_PlatformStackFeatureModel {
    private import PLEML::*;
    private import DE4SDV_VehicleSensingFeatureModel::VehicleSensingFeatureTree;

    #featureTree occurrence def <'PL-PLATFORM-STACK'> PlatformStackFeatureTree {
        doc /* Technical computing platform stack of one SoC. Each group selects
             * one realization for the main side or optional guest side. Every
             * feature keeps the PLEML Development binding time. */

        #feature occurrence <'F-PLATFORM-VEHICLE-APPLICATION'> vehicleApplication[1] {
            doc /* The driving or driver-assistance application that
                 * runs on the main side. */
        }
        #feature occurrence <'F-PLATFORM-VEHICLE-APPLICATION-AUTOWARE'> autoware[0..1] :> vehicleApplication default null {
            doc /* Autoware as the vehicle application: open-source
                 * autonomous-driving software on ROS 2. */
            assert constraint <'C011'> autowareRequiresLinux :> requiresFeatures {
                doc /* Autoware requires Linux on the main side (owner
                     * decision of 2026-10-22). */
                in occurrence constrainedFeatures = new FeatureOperand(that, linux);
            }
        }
        #feature occurrence <'F-PLATFORM-VEHICLE-APPLICATION-OPENPILOT'> openpilot[0..1] :> vehicleApplication default null {
            doc /* Openpilot as the vehicle application: the
                 * open-source driver-assistance software of comma.ai. */
            assert constraint openpilotExcludesUnsupportedMiddleware :> xorFeatures {
                doc /* No derivation rule exists for Openpilot with Android SDV
                     * or AUTOSAR Adaptive, so both pairs are unsupported. */
                in occurrence constrainedFeatures = new FeatureOperand(that, (androidSDV, autosarAdaptive));
            }
        }
        #feature occurrence <'F-PLATFORM-VEHICLE-APPLICATION-APOLLO'> apollo[0..1] :> vehicleApplication default null {
            doc /* Apollo as the vehicle application: the open-source
                 * autonomous-driving software of Baidu, with its own
                 * middleware, Cyber RT. */
            assert constraint apolloExcludesUnsupportedMiddleware :> xorFeatures {
                doc /* No derivation rule exists for Apollo with Android SDV
                     * or AUTOSAR Adaptive, so both pairs are unsupported. */
                in occurrence constrainedFeatures = new FeatureOperand(that, (androidSDV, autosarAdaptive));
            }
        }
        #feature occurrence <'F-PLATFORM-VEHICLE-APPLICATION-AUTOE2E'> autoE2E[0..1] :> vehicleApplication default null {
            doc /* AutoE2E as the vehicle application: the driving member of
                 * INC-DRIVING-001 (phase 3 candidate autoE2EDrivingStack,
                 * phase 9 of 2026-11-06). It plans from camera images and
                 * takes no LiDAR input, so it requires the camera feature
                 * and leaves LiDAR selectable (owner decision of
                 * 2026-11-02). */
            assert constraint <'C012'> autoE2ERequiresCamera :> requiresFeatures {
                doc /* AutoE2E plans from the images of six cameras: the
                     * camera is required, LiDAR and radar stay selectable
                     * (owner decision of 2026-11-02). */
                in occurrence constrainedFeatures = new FeatureOperand(that, VehicleSensingFeatureTree::camera);
            }
            assert constraint <'C013'> autoE2ERequiresLinux :> requiresFeatures {
                doc /* AutoE2E requires Linux on the main side (owner
                     * decision of 2026-11-06): the exported checkpoint's
                     * runtime, the simulator client and the phase 8
                     * realization are Linux-built. */
                in occurrence constrainedFeatures = new FeatureOperand(that, linux);
            }
            assert constraint autoE2EExcludesUnsupportedMiddleware :> xorFeatures {
                doc /* No derivation rule exists for AutoE2E with Android SDV,
                     * AUTOSAR Adaptive or no middleware. Those three pairs are
                     * unsupported; the one adapter is the mw::com binding code
                     * of its programs on Eclipse S-CORE. */
                in occurrence constrainedFeatures = new FeatureOperand(that, (androidSDV, autosarAdaptive, noMiddleware));
            }
        }
        #feature occurrence <'F-PLATFORM-VEHICLE-APPLICATION-VISIONPILOT'> visionPilot[0..1] :> vehicleApplication default null {
            doc /* VisionPilot as the vehicle application: the camera-only
                 * driver-assistance candidate of INC-DRIVING-002 (phase 3
                 * candidate visionPilotDrivingStack of 2026-11-14, added in
                 * phase 9). It reads one front-camera image and takes no
                 * LiDAR or radar input, so it requires the camera feature
                 * and leaves LiDAR and radar selectable. */
            assert constraint <'C014'> visionPilotRequiresCamera :> requiresFeatures {
                doc /* VisionPilot reads one front-camera image: the camera
                     * is required, LiDAR and radar stay selectable. */
                in occurrence constrainedFeatures = new FeatureOperand(that, VehicleSensingFeatureTree::camera);
            }
            assert constraint <'C015'> visionPilotRequiresLinux :> requiresFeatures {
                doc /* VisionPilot requires Linux on the main side: its live
                     * camera source uses V4L2, a Linux interface. The phase 8
                     * realization runs it as one Linux process. */
                in occurrence constrainedFeatures = new FeatureOperand(that, linux);
            }
            assert constraint visionPilotExcludesUnsupportedMiddleware :> xorFeatures {
                doc /* No derivation rule exists for VisionPilot with Android
                     * SDV, AUTOSAR Adaptive or no middleware. Those three pairs
                     * are unsupported; the one adapter is the DE4SDV S-CORE
                     * interface module on Eclipse S-CORE. */
                in occurrence constrainedFeatures = new FeatureOperand(that, (androidSDV, autosarAdaptive, noMiddleware));
            }
        }

        #feature occurrence <'F-PLATFORM-MIDDLEWARE'> middleware[1] {
            doc /* The middleware that the vehicle application integrates
                 * with, through the derived adapter. Eclipse S-CORE and
                 * AUTOSAR Adaptive run on the main side. The AAOS SDV
                 * partner runs in the guest (C009). */
        }
        #feature occurrence <'F-PLATFORM-MIDDLEWARE-ECLIPSE-SCORE'> eclipseSCORE[0..1] :> middleware default null {
            doc /* Eclipse S-CORE as the middleware: an open-source
                 * automotive middleware on the main side. */
            assert constraint <'C001'> eclipseSCOREExcludesAndroid :> xorFeatures {
                doc /* Eclipse S-CORE runs on the main side, and it targets
                     * Linux and QNX, not Android HLOS.
                     * Allowed operating systems: linux, qnx.
                     * The reviewed allowed list stays the source; this
                     * exclusion is its complement over the current options. */
                in occurrence constrainedFeatures = new FeatureOperand(that, android);
            }
        }
        #feature occurrence <'F-PLATFORM-MIDDLEWARE-ANDROID-SDV'> androidSDV[0..1] :> middleware default null {
            doc /* AAOS SDV as the middleware: the Android-based SDV
                 * middleware. It runs in the guest, not on the main
                 * side. */
            assert constraint <'C009'> androidSDVRequiresGuestAndroidSDV :> requiresFeatures {
                doc /* The AAOS SDV partner of the vehicle application runs
                     * in the guest: the guest middleware is AAOS SDV. */
                in occurrence constrainedFeatures = new FeatureOperand(that, guestAndroidSDV);
            }
        }
        #feature occurrence <'F-PLATFORM-MIDDLEWARE-AUTOSAR-ADAPTIVE'> autosarAdaptive[0..1] :> middleware default null {
            doc /* AUTOSAR Adaptive as the middleware: the
                 * service-oriented middleware standard of AUTOSAR, on
                 * the main side. */
            assert constraint <'C003'> autosarAdaptiveExcludesAndroid :> xorFeatures {
                doc /* AUTOSAR Adaptive runs on the main side, on Linux or
                     * QNX.
                     * Allowed operating systems: linux, qnx.
                     * The reviewed allowed list stays the source; this
                     * exclusion is its complement over the current options. */
                in occurrence constrainedFeatures = new FeatureOperand(that, android);
            }
        }
        #feature occurrence <'F-PLATFORM-MIDDLEWARE-NONE'> noMiddleware[0..1] :> middleware default null {
            doc /* No vehicle-level middleware: the vehicle application
                 * uses only its own communication, so no adapter is
                 * needed. */
        }

        #feature occurrence <'F-PLATFORM-OS'> operatingSystem[1] {
            doc /* The operating system of the main side: the execution
                 * domain that runs the vehicle application. With KVM, the
                 * main side is the KVM host. */
        }
        #feature occurrence <'F-PLATFORM-OS-LINUX'> linux[0..1] :> operatingSystem default null {
            doc /* Linux as the operating system of the main side. */
        }
        #feature occurrence <'F-PLATFORM-OS-ANDROID'> android[0..1] :> operatingSystem default null {
            doc /* Android HLOS as the operating system of the main
                 * side: the Android framework on a Linux kernel. */
        }
        #feature occurrence <'F-PLATFORM-OS-QNX'> qnx[0..1] :> operatingSystem default null {
            doc /* QNX Neutrino as the operating system of the main
                 * side: a commercial real-time operating system with a
                 * POSIX API. */
        }

        #feature occurrence <'F-PLATFORM-HYPERVISOR'> hypervisor[1] {
            doc /* The hypervisor that separates the execution domains
                 * on the SoC, or none. */
        }
        #feature occurrence <'F-PLATFORM-HYPERVISOR-QVM'> qvm[0..1] :> hypervisor default null {
            doc /* QNX QVM as the hypervisor: the commercial hypervisor
                 * of QNX. */
        }
        #feature occurrence <'F-PLATFORM-HYPERVISOR-ACRN'> acrn[0..1] :> hypervisor default null {
            doc /* ACRN as the hypervisor: an open-source hypervisor
                 * that runs each execution domain in a VM, the main
                 * side included. */
            assert constraint <'C004'> acrnExcludesQNX :> xorFeatures {
                doc /* With ACRN the main side runs as a guest of the
                     * hypervisor, and ACRN supports no QNX guest. So the
                     * main side cannot be QNX. */
                in occurrence constrainedFeatures = new FeatureOperand(that, qnx);
            }
        }
        #feature occurrence <'F-PLATFORM-HYPERVISOR-KVM'> kvm[0..1] :> hypervisor default null {
            doc /* KVM as the hypervisor: virtualization in the Linux
                 * kernel of the main side. The main side is the host,
                 * and the guest side runs in KVM VMs. */
            assert constraint <'C005'> kvmExcludesQNX :> xorFeatures {
                doc /* With KVM the main side is the KVM host, and KVM runs
                     * in a Linux kernel. So the main side cannot be QNX.
                     * Linux and Android HLOS, which has a Linux kernel,
                     * stay allowed. */
                in occurrence constrainedFeatures = new FeatureOperand(that, qnx);
            }
        }
        #feature occurrence <'F-PLATFORM-HYPERVISOR-NONE'> noHypervisor[0..1] :> hypervisor default null {
            doc /* No hypervisor: the SoC runs one execution domain,
                 * the main side. */
            assert constraint <'C007'> noHypervisorRequiresNoGuestOperatingSystem :> requiresFeatures {
                doc /* A guest needs a hypervisor: without one, there is no
                     * guest operating system. The rule covers every guest
                     * operating system, also a later one. */
                in occurrence constrainedFeatures = new FeatureOperand(that, noGuestOperatingSystem);
            }
        }

        #feature occurrence <'F-PLATFORM-GUEST-OS'> guestOperatingSystem[1] {
            doc /* The operating system of the guest side: a second
                 * execution domain on the same SoC, under the hypervisor,
                 * with one or more VMs. noGuestOperatingSystem selects no
                 * guest domain. */
        }
        #feature occurrence <'F-PLATFORM-GUEST-OS-ANDROID'> guestAndroid[0..1] :> guestOperatingSystem default null {
            doc /* Android HLOS as the operating system of the guest
                 * side. */
        }
        #feature occurrence <'F-PLATFORM-GUEST-OS-NONE'> noGuestOperatingSystem[0..1] :> guestOperatingSystem default null {
            doc /* No guest side: the SoC runs no second execution
                 * domain. */
        }

        #feature occurrence <'F-PLATFORM-GUEST-MIDDLEWARE'> guestMiddleware[1] {
            doc /* The middleware of the guest side, on the guest operating
                 * system, or none. */
        }
        #feature occurrence <'F-PLATFORM-GUEST-MIDDLEWARE-ANDROID-SDV'> guestAndroidSDV[0..1] :> guestMiddleware default null {
            doc /* AAOS SDV as the middleware of the guest side. */
            assert constraint <'C008'> guestAndroidSDVRequiresGuestAndroid :> requiresFeatures {
                doc /* AAOS SDV requires Android: the guest middleware runs on
                     * the Android of the guest. */
                in occurrence constrainedFeatures = new FeatureOperand(that, guestAndroid);
            }
        }
        #feature occurrence <'F-PLATFORM-GUEST-MIDDLEWARE-NONE'> noGuestMiddleware[0..1] :> guestMiddleware default null {
            doc /* No middleware on the guest side. */
        }
    }
}
