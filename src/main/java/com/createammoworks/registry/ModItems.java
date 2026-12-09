package com.createammoworks.registry;

import com.createammoworks.CreateAmmoworksMod;
import com.simibubi.create.content.processing.sequenced.SequencedAssemblyItem;
import net.minecraft.world.item.BucketItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModItems {
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(CreateAmmoworksMod.MOD_ID);

    // 3 Propellant Fluid Buckets
    public static final DeferredItem<BucketItem> STANDARD_GUNPOWDER_MIX_BUCKET = ITEMS.register(
            "standard_gunpowder_mix_bucket",
            () -> new BucketItem(ModFluids.STANDARD_GUNPOWDER_MIX.get(),
                    new Item.Properties().craftRemainder(Items.BUCKET).stacksTo(1))
    );
    public static final DeferredItem<BucketItem> REFINED_GUNPOWDER_MIX_BUCKET = ITEMS.register(
            "refined_gunpowder_mix_bucket",
            () -> new BucketItem(ModFluids.REFINED_GUNPOWDER_MIX.get(),
                    new Item.Properties().craftRemainder(Items.BUCKET).stacksTo(1))
    );
    public static final DeferredItem<BucketItem> BOOSTED_GUNPOWDER_MIX_BUCKET = ITEMS.register(
            "boosted_gunpowder_mix_bucket",
            () -> new BucketItem(ModFluids.BOOSTED_GUNPOWDER_MIX.get(),
                    new Item.Properties().craftRemainder(Items.BUCKET).stacksTo(1))
    );

    // 2 Brass Blanks
    public static final DeferredItem<Item> BRASS_BLANK = simple("brass_blank");
    public static final DeferredItem<Item> ANNEALED_BRASS_BLANK = simple("annealed_brass_blank");

    // 8 Finished Casings (Tier 1 unannealed + Tier 2 annealed)
    public static final DeferredItem<Item> SMALL_PISTOL_CASING = simple("small_pistol_casing");
    public static final DeferredItem<Item> HEAVY_PISTOL_CASING = simple("heavy_pistol_casing");
    public static final DeferredItem<Item> SHOTGUN_HULL = simple("shotgun_hull");
    public static final DeferredItem<Item> SMALL_RIFLE_CASING = simple("small_rifle_casing");
    public static final DeferredItem<Item> MEDIUM_RIFLE_CASING = simple("medium_rifle_casing");
    public static final DeferredItem<Item> BATTLE_RIFLE_CASING = simple("battle_rifle_casing");
    public static final DeferredItem<Item> MAGNUM_CASING = simple("magnum_casing");
    public static final DeferredItem<Item> ANTIMATERIEL_CASING = simple("antimateriel_casing");

    // 8 Casing Transitional Items
    public static final DeferredItem<SequencedAssemblyItem> INCOMPLETE_SMALL_PISTOL_CASING = transitional("incomplete_small_pistol_casing");
    public static final DeferredItem<SequencedAssemblyItem> INCOMPLETE_HEAVY_PISTOL_CASING = transitional("incomplete_heavy_pistol_casing");
    public static final DeferredItem<SequencedAssemblyItem> INCOMPLETE_SHOTGUN_HULL = transitional("incomplete_shotgun_hull");
    public static final DeferredItem<SequencedAssemblyItem> INCOMPLETE_SMALL_RIFLE_CASING = transitional("incomplete_small_rifle_casing");
    public static final DeferredItem<SequencedAssemblyItem> INCOMPLETE_MEDIUM_RIFLE_CASING = transitional("incomplete_medium_rifle_casing");
    public static final DeferredItem<SequencedAssemblyItem> INCOMPLETE_BATTLE_RIFLE_CASING = transitional("incomplete_battle_rifle_casing");
    public static final DeferredItem<SequencedAssemblyItem> INCOMPLETE_MAGNUM_CASING = transitional("incomplete_magnum_casing");
    public static final DeferredItem<SequencedAssemblyItem> INCOMPLETE_ANTIMATERIEL_CASING = transitional("incomplete_antimateriel_casing");

    // 6 Bullet Sub-parts
    public static final DeferredItem<Item> UNFORMED_COPPER_BULLET = simple("unformed_copper_bullet");
    public static final DeferredItem<Item> ZINC_CORE = simple("zinc_core");
    public static final DeferredItem<Item> IRON_CORE = simple("iron_core");
    public static final DeferredItem<Item> ZINC_JACKET = simple("zinc_jacket");
    public static final DeferredItem<Item> COPPER_JACKET = simple("copper_jacket");
    public static final DeferredItem<Item> HEAVY_COPPER_JACKET = simple("heavy_copper_jacket");

    // 6 Finished Bullets
    public static final DeferredItem<Item> LIGHT_COPPER_BULLET = simple("light_copper_bullet");
    public static final DeferredItem<Item> FMJ_BULLET = simple("fmj_bullet");
    public static final DeferredItem<Item> HEAVY_BULLET = simple("heavy_bullet");
    public static final DeferredItem<Item> AP_BULLET = simple("ap_bullet");
    public static final DeferredItem<Item> PRECISION_HEAVY_BULLET = simple("precision_heavy_bullet");
    public static final DeferredItem<Item> SHOTGUN_PELLET_CLUSTER = simple("shotgun_pellet_cluster");

    // 4 Bullet Transitional Items
    public static final DeferredItem<SequencedAssemblyItem> INCOMPLETE_FMJ_BULLET = transitional("incomplete_fmj_bullet");
    public static final DeferredItem<SequencedAssemblyItem> INCOMPLETE_HEAVY_BULLET = transitional("incomplete_heavy_bullet");
    public static final DeferredItem<SequencedAssemblyItem> INCOMPLETE_AP_BULLET = transitional("incomplete_ap_bullet");
    public static final DeferredItem<SequencedAssemblyItem> INCOMPLETE_PRECISION_HEAVY_BULLET = transitional("incomplete_precision_heavy_bullet");

    private static DeferredItem<Item> simple(String name) {
        return ITEMS.registerSimpleItem(name, new Item.Properties());
    }

    private static DeferredItem<SequencedAssemblyItem> transitional(String name) {
        return ITEMS.register(name, () -> new SequencedAssemblyItem(new Item.Properties()));
    }

    private ModItems() {}

    public static void register(IEventBus modEventBus) {
        ITEMS.register(modEventBus);
    }
}
