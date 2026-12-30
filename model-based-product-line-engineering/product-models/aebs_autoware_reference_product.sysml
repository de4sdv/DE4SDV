/*
 * DE4SDV AEBS Autoware reference member product — composite projection.
 *
 * This is a hand-authored composite product model that ties together the
 * projection of the platform-stack shared asset, the vehicle sensing boundary,
 * and the AEBS physical software realization into one AEBS-equipped member.
 *
 * The platform-stack variant selections for this product are documented in
 * the PLEML feature configuration
 * (feature-configurations/aebs_autoware_linux_lidar_camera.sysml) and resolved
 * in the generated projection (aebs_autoware_linux_lidar_camera.sysml).
 * This composite model types its platform stack by that projection and
 * composes it with the sensing boundary and AEBS physical software to make
 * the full product-level traceability visible:
 *
 *   platform stack (Autoware on Linux)
 *     -> sensing boundary (LiDAR + camera + IMU + wheel odometry)
 *       -> perception pipeline (raw sensor data to object-level output)
 *         -> AEBS physical software (AEB node consuming ROS 2 topics)
 *
 * The sensing selections (LiDAR + camera) match the feature configuration.
 * The common motion sensors (IMU, wheel odometry) are present in all member
 * products per the feature model (mandatory, not a feature).
 *
 * Scope:
 *   - Composition of platform stack, sensing boundary, and AEBS software
 *   - Product-level traceability dependencies (sensors to AEB node, AEBS
 *     required boundaries to platform elements)
 *   - Allocation links from AEBS logical architecture to physical software
 *
 * Out of scope:
 *   - Vehicle-level middleware integration (S-CORE, Android SDV) — this
 *     product selects no vehicle-level middleware
 *   - Brake actuation, vehicle command gate, MRM handler
 *   - Runtime deployment configuration (INC-AEBS-008)
 *   - Evidence generation (INC-AEBS-009)
 *
 * Relationship to PLE:
 *   The platform-stack projection is generated from the receipt of the
 *   feature configuration.
 *   The composite uses separate hardware groups and perception software.
 *   The configuration selects the sensor categories. This composite does
 *   not resolve the optional parts or assign a processor to the pipeline.
 */

package DE4SDV_AEBSAutowareReferenceProduct {
  private import DE4SDV_AEBSAutowareLinuxLidarCameraProductModel::AEBSAutowareLinuxLidarCamera;
  private import DE4SDV_SDVPlatformStack::*;
  private import DE4SDV_VehicleSensingBoundary::*;
  private import DE4SDV_AEBSPhysicalSoftwareRealization::*;
  private import DE4SDV_AEBSLogicalArchitecture::*;
  private import DE4SDV_AEBSProductLineScope::*;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import Views::*;

  part def AEBSAutowareReferenceProduct :> StandaloneAutowareAEBSReferenceMember {
    doc /*
     * Composite AEBS reference member product. Specializes the governed
     * planned-member decision (StandaloneAutowareAEBSReferenceMember in
     * DE4SDV_AEBSProductLineScope), so this composite carries the
     * ProductLineMemberProduct lineage that product-line queries resolve.
     *
     * Platform: Autoware on Linux, no vehicle-level middleware, no hypervisor.
     * Sensing: LiDAR + camera perception sensors, IMU + wheel odometry common.
     * AEBS: Vehicle-target forward collision mitigation only.
     *
     * This product composes the platform stack with the sensing boundary
     * and the AEBS physical software realization. It makes the traceability
     * from physical sensors through ROS 2 topics to the AEB node visible
     * in a single product-level view.
     */

    /* Platform stack — typed by the generated projection
     * (aebs_autoware_linux_lidar_camera.sysml), which resolves the
     * variant selections of the shared-asset superset. */
    part platformStack : AEBSAutowareLinuxLidarCamera;

    // This standalone member requires the perception group. The categories remain unresolved here.
    part motionSensors : MotionSensorsEERealization;
    part perceptionSensors : PerceptionSensorsEERealization;
    part perceptionSoftware : PerceptionSoftwareRealization;

    /* AEBS physical software — the Autoware AEB node and its required boundaries. */
    part aebsSoftware : VehicleTargetAEBSSoftwareRealization;

    /* AEBS logical system — the technology-neutral logical architecture. */
    part aebsLogicalSystem : VehicleTargetAEBSLogicalSystem;

    /*
     * These dependencies trace application inputs. They do not place sensors
     * or perception software on the central computer.
     */
    dependency productMotionSensorsToPlatformStack from motionSensors to platformStack;
    dependency productPerceptionSensorsToPlatformStack from perceptionSensors to platformStack;
    dependency productPerceptionSoftwareToPlatformStack from perceptionSoftware to platformStack;

    /*
     * Product-level traceability: the AEB node's ROS 2 topic inputs trace
     * back to sensors and the perception pipeline. Key links (declared in
     * DE4SDV_VehicleSensingBoundary, visible through import):
     *
     *   LiDARSensorBoundary -> PointCloud2Message (AEB node port pointCloudIn)
     *   IMUSensorBoundary -> ImuMessage (AEB node port imuIn)
     *   WheelOdometrySensorBoundary -> VelocityReportMessage (AEB node port velocityIn)
     *   PerceptionPipelineBoundary -> PredictedObjectsMessage (AEB node port predictedObjectsIn)
     */

    /*
     * Product-level traceability: the AEBS logical-to-physical allocation is
     * declared in DE4SDV_AEBSPhysicalSoftwareRealization. The logical
     * system's responsibilities are allocated to the AEB node with typed
     * coverage records (available, partial, missing).
     */
    doc /*
     * Canonical-architecture binding: the composite usages above are
     * product-level instances, while the canonical allocation and evidence
     * records bind the canonical usages
     * DE4SDV_AEBSLogicalArchitecture::system and
     * DE4SDV_AEBSPhysicalSoftwareRealization::physicalSoftware. The
     * explicit dependencies below record this product's instances as bound
     * to those canonical elements. These are model-native reference
     * dependencies only, and no executable semantic query maps them yet.
     * Accordingly, reachability through the revision-bound API is not claimed
     * by this binding, and the composite does not own the canonical records.
     *
     * Bounded projection limitation (unchanged): importing the packages
     * does not transfer instance-level identity. The explicit reference
     * dependencies do not restate the canonical allocations at product
     * level. Platform-stack variant selections are resolved only in the
     * generated projection (aebs_autoware_linux_lidar_camera.sysml), and
     * sensing-boundary perception-sensor selections live in the
     * feature configuration, not in this composite. Product-level trace claims
     * must still cite the canonical allocation records. These dependencies
     * make the binding path explicit, and they do not make this composite a
     * resolved configured product.
     */
    dependency aebsLogicalSystemBindingToCanonicalSystem
      from aebsLogicalSystem
      to DE4SDV_AEBSLogicalArchitecture::system;
    dependency aebsSoftwareBindingToCanonicalPhysicalSoftware
      from aebsSoftware
      to DE4SDV_AEBSPhysicalSoftwareRealization::physicalSoftware;
  }

  /*
   * SAF physical-domain concerns and views.
   *
   * Uses SAF PhysicalLogicalMappingViewpoint (P8_PLOM) for the
   * product-level traceability view — not an invented viewpoint. The
   * composite product maps logical architecture to physical software
   * realization, which is exactly what P8_PLOM addresses.
   *
   * Uses SAF PhysicalStructureDefinitionViewpoint (P2_PSTD) for the
   * product structure view showing the composition of platform stack,
   * sensing boundary, and AEBS software.
   */

  concern productStructureConcern : PhysicalStructureConcern {
    doc /*
     * Reviewers need the product-level composition visible: platform stack,
     * sensing boundary, AEBS physical software, and their structural
     * relationships.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern productMappingConcern : PhysicalLogicalMappingConcern {
    doc /*
     * Reviewers need the product-level traceability visible: which physical
     * elements (sensors, AEB node, required boundaries) realize which logical
     * responsibilities, and where the gaps are.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view productStructureView {
    viewpoint selectedPhysicalStructureViewpoint : PhysicalStructureDefinitionViewpoint {
      frame productStructureConcern;
    }

    expose AEBSAutowareReferenceProduct;
    expose SDVPlatformStack;
    expose MotionSensorsEERealization;
    expose PerceptionSensorsEERealization;
    expose PerceptionSoftwareRealization;
    expose VehicleTargetAEBSSoftwareRealization;
    expose VehicleTargetAEBSLogicalSystem;
    expose AEBSAutowareLinuxLidarCamera;
    render asTreeDiagram;
  }

  view productMappingView {
    viewpoint selectedPhysicalLogicalMappingViewpoint : PhysicalLogicalMappingViewpoint {
      frame productMappingConcern;
    }

    expose AEBSAutowareReferenceProduct;
    render asTreeDiagram;
  }
}
