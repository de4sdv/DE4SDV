// Host render harness of the scene drawing app: Robolectric in its native graphics mode on a plain JVM, with no
// Android Gradle Plugin and no Android SDK. Every artifact is pinned by SHA-256 in gradle/verification-metadata.xml.
// The build and cache directories live outside the source tree (DE4SDV_RENDER_BUILD_DIR, --project-cache-dir).
import java.util.Properties
import java.util.zip.ZipFile

plugins { java }

repositories {
    mavenCentral()
    // Robolectric's own two androidx.test modules are published on Google's Maven repository only. That repository
    // serves these two and nothing else, and these two come from nowhere else.
    exclusiveContent {
        forRepository { google() }
        filter {
            includeModule("androidx.test", "monitor")
            includeModule("androidx.test.espresso", "espresso-idling-resource")
        }
    }
}

val robolectricVersion = "4.18.1"
val androidAllVersion = "15-robolectric-14663667-2-i7" // SDK level 35, as Robolectric 4.18.1 maps it
val androidAll = "org.robolectric:android-all-instrumented:$androidAllVersion"

// Robolectric's androidx artifacts are AARs: hand the JVM their classes.jar.
abstract class AarClassesJar : TransformAction<TransformParameters.None> {
    @get:InputArtifact abstract val inputArtifact: Provider<FileSystemLocation>
    override fun transform(outputs: TransformOutputs) {
        val aar = inputArtifact.get().asFile
        val out = outputs.file(aar.nameWithoutExtension + ".jar")
        ZipFile(aar).use { z ->
            z.getInputStream(z.getEntry("classes.jar")).use { i -> out.outputStream().use { o -> i.copyTo(o) } }
        }
    }
}
val artifactType = Attribute.of("artifactType", String::class.java)

val androidRuntime: Configuration by configurations.creating { isTransitive = false }

dependencies {
    registerTransform(AarClassesJar::class) {
        from.attribute(artifactType, "aar")
        to.attribute(artifactType, "jar")
    }
    compileOnly(androidAll)
    // The instrumented SDK jar's View implements Robolectric's bytecode interfaces: a View of ../app/src compiles
    // only with them on the class path, as the test sources' views do.
    compileOnly("org.robolectric:robolectric:$robolectricVersion")
    testCompileOnly(androidAll)
    testRuntimeOnly(androidAll)
    androidRuntime(androidAll)
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.robolectric:robolectric:$robolectricVersion")
}

configurations.matching { it.name in setOf("compileClasspath", "testCompileClasspath", "testRuntimeClasspath") }
    .configureEach { attributes { attribute(artifactType, "jar") } }

// The main source set is the scene app's own sources and bundled resources, compiled whole.
sourceSets {
    main {
        java.setSrcDirs(listOf("../app/src"))
        resources.setSrcDirs(listOf("../app/resources"))
    }
}

layout.buildDirectory.set(file(providers.environmentVariable("DE4SDV_RENDER_BUILD_DIR")
    .getOrElse(System.getProperty("java.io.tmpdir") + "/de4sdv-host-render-build")))

val depsFile = layout.buildDirectory.file("robolectric-deps.properties")
val testTmp = layout.buildDirectory.dir("tmp/test-jvm")

// Robolectric reads the SDK jar from the verified Gradle artifact, never from its own download.
val writeRobolectricDeps by tasks.registering {
    val runtime: FileCollection = androidRuntime
    val out = depsFile
    val key = "org.robolectric:android-all-instrumented:$androidAllVersion"
    inputs.files(runtime)
    outputs.file(out)
    doLast {
        val props = Properties()
        props.setProperty(key, runtime.singleFile.absolutePath)
        out.get().asFile.outputStream().use { props.store(it, null) }
    }
}

// The tool facts a render run's manifests need: the resolved Robolectric version and the SDK jar it renders with.
val writeRenderTools by tasks.registering {
    val root = configurations.named("testRuntimeClasspath").flatMap { it.incoming.resolutionResult.rootComponent }
    val runtime: FileCollection = androidRuntime
    val out = layout.buildDirectory.file("render-tools.json")
    inputs.files(runtime)
    outputs.file(out)
    outputs.upToDateWhen { false }
    doLast {
        val seen = mutableSetOf<ResolvedComponentResult>()
        val queue = ArrayDeque(listOf(root.get()))
        while (queue.isNotEmpty()) {
            val c = queue.removeFirst()
            if (seen.add(c)) {
                c.dependencies.filterIsInstance<ResolvedDependencyResult>().forEach { queue.add(it.selected) }
            }
        }
        val robolectric = seen.mapNotNull { it.moduleVersion }
            .single { it.group == "org.robolectric" && it.name == "robolectric" }.version
        val file = runtime.singleFile.absolutePath
        out.get().asFile.writeText("{\"robolectric\": \"$robolectric\", \"androidRuntimeArtifact\": " +
            "{\"coordinates\": \"$androidAll\", \"file\": \"$file\"}}\n")
    }
}

tasks.test {
    dependsOn(writeRobolectricDeps)
    useJUnit()
    outputs.upToDateWhen { false }
    val tmp = testTmp
    doFirst { tmp.get().asFile.mkdirs() }
    systemProperty("robolectric-deps.properties", depsFile.get().asFile.absolutePath)
    systemProperty("java.io.tmpdir", testTmp.get().asFile.absolutePath)
    systemProperty("java.awt.headless", "true")
    // No download at test time: any HTTP or HTTPS request of the test JVM goes to a closed port.
    systemProperty("http.proxyHost", "127.0.0.1")
    systemProperty("http.proxyPort", "9")
    systemProperty("https.proxyHost", "127.0.0.1")
    systemProperty("https.proxyPort", "9")
    for (key in listOf("de4sdv.render.out", "de4sdv.render.cases", "de4sdv.render.widthPx", "de4sdv.render.heightPx",
            "de4sdv.render.codeCommit", "de4sdv.render.sceneFile", "de4sdv.render.looks", "de4sdv.render.palettes")) {
        providers.systemProperty(key).orNull?.let { systemProperty(key, it) }
    }
    testLogging {
        events("failed", "skipped")
        exceptionFormat = org.gradle.api.tasks.testing.logging.TestExceptionFormat.FULL
    }
}
