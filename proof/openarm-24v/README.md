# Which 24 V spare goes with the OpenArm bundle?

Choose the drive on the bundle page. Read the motor revision beside that choice. Then check the selected spare against **both** fields. The model number is the same for the two choices.

| Robotopian bundle | Eight DM-J4310-2EC motors | One matching spare |
| --- | --- | --- |
| [V3 Drive, 24 V](https://robotopian.com/products/openarm-open-source-humanoid-robot-arm?variant=43532133072986) | V1.1 | [V3, V1.1](https://robotopian.com/products/damiao-dm-j4310-2ec-servo-motor?variant=42968542183514) |
| [V4 Drive, 24 V](https://robotopian.com/products/openarm-open-source-humanoid-robot-arm?variant=43532133105754) | V1.2 | [V4, V1.2](https://robotopian.com/products/damiao-dm-j4310-2ec-servo-motor?variant=42968542707802) |

We switched from V3 to V4 and back on both pages on December 30, 2026. The rows identify this seller's options. For a repair, check the revision on the installed unit. The [supplier's manual index](https://robotopian.com/community/wiki/damiao/damiao-dm-j4310-2ec-servo-motor) provides the motor documentation.

## Before a box leaves

For an order that already specifies the V4 option, send the supplier this line.

> Please check the revision on each motor and put the same line on the outer label and packing list. DM-J4310-2EC · 24 V · V4 Drive · V1.2 · 8 motors.

If the shipment is split, ask for the actual count on each box. Record that count once per box and reconcile the sum with the order. A label is a receiving check. It cannot verify the contents of a sealed box.

## Try the two packing lists

1. Save [order.json](order.json) with **Download raw file**. This is a fictional V4 order. Box A and Box B show two versions of the same offer.
2. In [MachineRiver](https://machineriver.com/compare?from=parts-desk), choose **Import JSON**, **Load JSON file**, then **Compare lists**.
3. Choose **Before**. All eight motors need clarification. Choose **After**. All eight match. Replace only the offered V1.2 with V1.1 and all eight require review again.

## For a purchasing agent

The store's [selected options](webmcp.json) illustrate why a model match alone is insufficient. In this reading, WebMCP `get_product` returned the drive on the selected bundle and the drive plus revision on the selected spare. The page displayed both. A purchase order should preserve a distinct revision field. If the bundle result omits it, check the selected page or ask for written confirmation. Picking the first revision mentioned anywhere in the description can give the wrong answer.
