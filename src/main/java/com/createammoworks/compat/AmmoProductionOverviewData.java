package com.createammoworks.compat;

import com.createammoworks.registry.ModFluids;
import com.createammoworks.registry.ModItems;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.level.material.Fluid;

import java.util.List;
import java.util.function.Supplier;

public record AmmoProductionOverviewData(
        String ammoId,
        int stackSize,
        Supplier<? extends Item> casing,
        int casingYield,
        boolean annealed,
        Supplier<? extends Item> bullet,
        BulletKind bulletKind,
        Supplier<? extends Fluid> propellant,
        int propellantTier,
        int propellantMb,
        boolean prePressed
) {
    public enum BulletKind {
        LIGHT_COPPER,
        FMJ,
        HEAVY,
        AP,
        PRECISION_HEAVY,
        PELLET
    }

    public static final Ingredient TAG_BRASS_PLATES = cTag("plates/brass");
    public static final Ingredient TAG_COPPER_PLATES = cTag("plates/copper");
    public static final Ingredient TAG_ZINC_PLATES = cTag("plates/zinc");
    public static final Ingredient TAG_ZINC_INGOTS = cTag("ingots/zinc");
    public static final Ingredient TAG_IRON_INGOTS = cTag("ingots/iron");
    public static final Ingredient TAG_IRON_NUGGETS = cTag("nuggets/iron");
    public static final Ingredient TAG_ZINC_NUGGETS = cTag("nuggets/zinc");
    public static final Ingredient TAG_GUNPOWDERS = cTag("gunpowders");

    private static Ingredient cTag(String path) {
        return Ingredient.of(ItemTags.create(ResourceLocation.fromNamespaceAndPath("c", path)));
    }

    public static ItemStack optionalItem(String namespace, String path) {
        return BuiltInRegistries.ITEM.getOptional(ResourceLocation.fromNamespaceAndPath(namespace, path))
                .map(ItemStack::new)
                .orElse(ItemStack.EMPTY);
    }

    public ItemStack createAmmoStack() {
        Item ammoItem = BuiltInRegistries.ITEM.getOptional(ResourceLocation.fromNamespaceAndPath("tacz", "ammo"))
                .orElse(Items.AIR);
        if (ammoItem == Items.AIR) {
            return ItemStack.EMPTY;
        }
        ItemStack stack = new ItemStack(ammoItem, 1);
        CompoundTag tag = new CompoundTag();
        tag.putString("AmmoId", "tacz:" + ammoId);
        stack.set(DataComponents.CUSTOM_DATA, CustomData.of(tag));
        stack.set(DataComponents.MAX_STACK_SIZE, stackSize);
        return stack;
    }

    public List<Ingredient> bulletSubIngredients() {
        return switch (bulletKind) {
            case LIGHT_COPPER -> List.of(TAG_COPPER_PLATES);
            case FMJ -> List.of(Ingredient.of(ModItems.UNFORMED_COPPER_BULLET.get()), Ingredient.of(ModItems.ZINC_CORE.get()));
            case HEAVY -> List.of(Ingredient.of(ModItems.ZINC_JACKET.get()), Ingredient.of(ModItems.IRON_CORE.get()));
            case AP -> List.of(Ingredient.of(ModItems.COPPER_JACKET.get()), Ingredient.of(ModItems.IRON_CORE.get()));
            case PRECISION_HEAVY -> List.of(Ingredient.of(ModItems.HEAVY_COPPER_JACKET.get()), Ingredient.of(ModItems.IRON_CORE.get()));
            case PELLET -> List.of(TAG_IRON_NUGGETS);
        };
    }

    public static final List<AmmoProductionOverviewData> ALL_AMMO = List.of(
            // Group 1: small_pistol_casing (32)
            new AmmoProductionOverviewData("22wmr", 64, ModItems.SMALL_PISTOL_CASING, 32, false, ModItems.LIGHT_COPPER_BULLET, BulletKind.LIGHT_COPPER, ModFluids.STANDARD_GUNPOWDER_MIX, 1, 1, false),
            new AmmoProductionOverviewData("9mm", 60, ModItems.SMALL_PISTOL_CASING, 32, false, ModItems.FMJ_BULLET, BulletKind.FMJ, ModFluids.REFINED_GUNPOWDER_MIX, 2, 2, false),
            new AmmoProductionOverviewData("46x30", 60, ModItems.SMALL_PISTOL_CASING, 32, false, ModItems.AP_BULLET, BulletKind.AP, ModFluids.REFINED_GUNPOWDER_MIX, 2, 2, true),
            new AmmoProductionOverviewData("57x28", 60, ModItems.SMALL_PISTOL_CASING, 32, false, ModItems.AP_BULLET, BulletKind.AP, ModFluids.BOOSTED_GUNPOWDER_MIX, 3, 2, false),

            // Group 2: heavy_pistol_casing (16)
            new AmmoProductionOverviewData("762x25", 60, ModItems.HEAVY_PISTOL_CASING, 16, false, ModItems.FMJ_BULLET, BulletKind.FMJ, ModFluids.STANDARD_GUNPOWDER_MIX, 1, 2, false),
            new AmmoProductionOverviewData("45acp", 60, ModItems.HEAVY_PISTOL_CASING, 16, false, ModItems.HEAVY_BULLET, BulletKind.HEAVY, ModFluids.REFINED_GUNPOWDER_MIX, 2, 3, false),
            new AmmoProductionOverviewData("357mag", 48, ModItems.HEAVY_PISTOL_CASING, 16, false, ModItems.HEAVY_BULLET, BulletKind.HEAVY, ModFluids.REFINED_GUNPOWDER_MIX, 2, 5, true),
            new AmmoProductionOverviewData("50ae", 48, ModItems.HEAVY_PISTOL_CASING, 16, false, ModItems.PRECISION_HEAVY_BULLET, BulletKind.PRECISION_HEAVY, ModFluids.BOOSTED_GUNPOWDER_MIX, 3, 8, false),

            // Group 3: small_rifle_casing (16, annealed)
            new AmmoProductionOverviewData("545x39", 60, ModItems.SMALL_RIFLE_CASING, 16, true, ModItems.LIGHT_COPPER_BULLET, BulletKind.LIGHT_COPPER, ModFluids.STANDARD_GUNPOWDER_MIX, 1, 3, false),
            new AmmoProductionOverviewData("556x45", 60, ModItems.SMALL_RIFLE_CASING, 16, true, ModItems.FMJ_BULLET, BulletKind.FMJ, ModFluids.REFINED_GUNPOWDER_MIX, 2, 3, false),
            new AmmoProductionOverviewData("58x42", 60, ModItems.SMALL_RIFLE_CASING, 16, true, ModItems.AP_BULLET, BulletKind.AP, ModFluids.REFINED_GUNPOWDER_MIX, 2, 3, true),

            // Group 4: medium_rifle_casing (12, annealed)
            new AmmoProductionOverviewData("762x39", 60, ModItems.MEDIUM_RIFLE_CASING, 12, true, ModItems.FMJ_BULLET, BulletKind.FMJ, ModFluids.STANDARD_GUNPOWDER_MIX, 1, 4, false),
            new AmmoProductionOverviewData("300blk", 50, ModItems.MEDIUM_RIFLE_CASING, 12, true, ModItems.HEAVY_BULLET, BulletKind.HEAVY, ModFluids.REFINED_GUNPOWDER_MIX, 2, 3, false),
            new AmmoProductionOverviewData("68x51fury", 60, ModItems.MEDIUM_RIFLE_CASING, 12, true, ModItems.AP_BULLET, BulletKind.AP, ModFluids.REFINED_GUNPOWDER_MIX, 2, 5, true),

            // Group 5: battle_rifle_casing (10, annealed)
            new AmmoProductionOverviewData("762x54", 60, ModItems.BATTLE_RIFLE_CASING, 10, true, ModItems.FMJ_BULLET, BulletKind.FMJ, ModFluids.STANDARD_GUNPOWDER_MIX, 1, 6, false),
            new AmmoProductionOverviewData("792x57", 36, ModItems.BATTLE_RIFLE_CASING, 10, true, ModItems.AP_BULLET, BulletKind.AP, ModFluids.REFINED_GUNPOWDER_MIX, 2, 5, false),
            new AmmoProductionOverviewData("30_06", 36, ModItems.BATTLE_RIFLE_CASING, 10, true, ModItems.AP_BULLET, BulletKind.AP, ModFluids.REFINED_GUNPOWDER_MIX, 2, 8, true),
            new AmmoProductionOverviewData("308", 48, ModItems.BATTLE_RIFLE_CASING, 10, true, ModItems.FMJ_BULLET, BulletKind.FMJ, ModFluids.BOOSTED_GUNPOWDER_MIX, 3, 7, false),

            // Group 6: magnum_casing (8, annealed)
            new AmmoProductionOverviewData("45_70", 48, ModItems.MAGNUM_CASING, 8, true, ModItems.HEAVY_BULLET, BulletKind.HEAVY, ModFluids.BOOSTED_GUNPOWDER_MIX, 3, 8, false),
            new AmmoProductionOverviewData("500mag", 42, ModItems.MAGNUM_CASING, 8, true, ModItems.PRECISION_HEAVY_BULLET, BulletKind.PRECISION_HEAVY, ModFluids.BOOSTED_GUNPOWDER_MIX, 3, 12, true),

            // Group 7: antimateriel_casing (4, annealed)
            new AmmoProductionOverviewData("338", 30, ModItems.ANTIMATERIEL_CASING, 4, true, ModItems.PRECISION_HEAVY_BULLET, BulletKind.PRECISION_HEAVY, ModFluids.BOOSTED_GUNPOWDER_MIX, 3, 18, false),
            new AmmoProductionOverviewData("50bmg", 30, ModItems.ANTIMATERIEL_CASING, 4, true, ModItems.PRECISION_HEAVY_BULLET, BulletKind.PRECISION_HEAVY, ModFluids.BOOSTED_GUNPOWDER_MIX, 3, 30, true),

            // Group 8: shotgun_hull (8)
            new AmmoProductionOverviewData("12g", 36, ModItems.SHOTGUN_HULL, 8, false, ModItems.SHOTGUN_PELLET_CLUSTER, BulletKind.PELLET, ModFluids.STANDARD_GUNPOWDER_MIX, 1, 12, false)
    );
}
