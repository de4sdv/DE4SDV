# Option A, kept as the first fallback (rejected as the design)

This directory holds the **previous revision** of the observation path,
unchanged. It was designed first, recommended, and rejected in the S1–S5
review. The recommendation rested on a false premise that the S-CORE publisher
was a foreign slice already running, when it is this slice's uncompiled code.
Furthermore, MAP-DRIVING-OPERATIONAL-STATE maps the three events onto **one
typed VSIDL message**, `DrivingOperationalState`. Option B — the current
design — is that.

## What it is

```
S-CORE publisher: protobuf wire format of de4sdv.driving.v1.DrivingOperationalState
  → SOME/IP event payload: those bytes, unchanged
  → SDV Core broker: message_translation_mode INTERPRET_AS_BYTES
  → Data Tunnel topic: com.android.sdv.someip.De4sdvDrivingOperationalStateFrame
                       { bytes data = 1; variable_type_max_size = 2048 }
  → IVI app: SlotFramer locates the message in the delivered bytes, the generated
             parser decodes it, the record is built from the parsed message
```

The broker fact behind it still stands: a protobuf payload can cross the broker
only as bytes. REFLECTION translates a SOME/IP *struct*, and no
`type_definition` turns protobuf tags into fields.

## Why it is not the design

The topic's type would be a carrier, not the ICD's message. The model says the topic
is `DrivingOperationalState`; a bytes carrier makes that sentence false. Fixing it
on paper is a **model amendment**, which is the owner's decision — not something an
implementer may do because the code was easier.

## What would have to change to take it

1. **Model amendment** to MAP-DRIVING-OPERATIONAL-STATE (and ICD §3): set the
   topic type to a bytes carrier decoded at the observer.
2. **Owner decision**, recorded with the reason (a broker limit, or a gate failure
   in option B).
3. Restore the files below and the app's `SlotFramer` + `OperationalDataDecoder`
   path. Rebuild the core image with the carrier proto and `INTERPRET_AS_BYTES`.
   The old `tests/test_contract_and_framing.py` is here too.

Cost, from the previous estimate: about 4 h on the VM, plus the paperwork. The
core build takes 1.5 h; the app and slot framing are already written and tested
locally.

## What is here

| Path | Old role |
|---|---|
| `contract/de4sdv_driving_operational_state_frame.proto` | the catalog carrier type (`bytes data = 1`, 2048) |
| `contract/observed/de4sdv_driving_operational_state.proto` | the protobuf payload schema the S-CORE side serialized (doubles for times) |
| `interop/de4sdv_driving_operational_state.vsidl` | the `INTERPRET_AS_BYTES` mapping, three events to one topic |
| `interop/de4sdv_driving_operational_state_bundle.vsidl` | the broker's publisher declaration for the carrier |
| `interop/broker_acl_append.textproto` | the broker publish ACL for the carrier message |
| `interop/acl/*.textproto` | the ACL pair naming the carrier message |
| `app/proto/…frame.proto` | the app's annotation-free copy of the carrier |
| `app/src/.../SlotFramer.java` | locates the ICD message inside the delivered bytes, names the layout |
| `app/src/.../OperationalStateDecoder.java` | parses the payload, builds the record, prints the logcat line |
| `app/tests/.../SlotFramerTest.java` | the framer's JVM test |
| `tests/test_contract_and_framing.py` | the old local contract test (28-field schema, carrier bound, slot layouts) |

**These files are exactly as they were.** Their comments reference the old layout
(`../observed/`, `app/proto`, `GatewayStateSubscriber.java`, the 28-field
table). They stay unedited because a fallback is useful only when it preserves
what was reviewed. Read them as a historical record; current `check` scripts
ignore this directory. `stage_ivi_observer.sh check` actively fails if a
`bytes data` type reappears in `app/`.
