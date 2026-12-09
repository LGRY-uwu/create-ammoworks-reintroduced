package com.createammoworks.registry;

import com.createammoworks.CreateAmmoworksMod;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModCreativeTabs {
    public static final DeferredRegister<CreativeModeTab> TABS =
            DeferredRegister.create(Registries.CREATIVE_MODE_TAB, CreateAmmoworksMod.MOD_ID);

    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> MAIN_TAB = TABS.register(
            "main",
            () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.create_ammoworks"))
                    .icon(() -> ModItems.FMJ_BULLET.get().getDefaultInstance())
                    .displayItems((parameters, output) -> {
                        // Blanks
                        output.accept(ModItems.BRASS_BLANK.get());
                        output.accept(ModItems.ANNEALED_BRASS_BLANK.get());

                        // Casings
                        output.accept(ModItems.SMALL_PISTOL_CASING.get());
                        output.accept(ModItems.HEAVY_PISTOL_CASING.get());
                        output.accept(ModItems.SHOTGUN_HULL.get());
                        output.accept(ModItems.SMALL_RIFLE_CASING.get());
                        output.accept(ModItems.MEDIUM_RIFLE_CASING.get());
                        output.accept(ModItems.BATTLE_RIFLE_CASING.get());
                        output.accept(ModItems.MAGNUM_CASING.get());
                        output.accept(ModItems.ANTIMATERIEL_CASING.get());

                        // Bullet sub-parts
                        output.accept(ModItems.UNFORMED_COPPER_BULLET.get());
                        output.accept(ModItems.ZINC_CORE.get());
                        output.accept(ModItems.IRON_CORE.get());
                        output.accept(ModItems.ZINC_JACKET.get());
                        output.accept(ModItems.COPPER_JACKET.get());
                        output.accept(ModItems.HEAVY_COPPER_JACKET.get());

                        // Finished bullets
                        output.accept(ModItems.LIGHT_COPPER_BULLET.get());
                        output.accept(ModItems.FMJ_BULLET.get());
                        output.accept(ModItems.HEAVY_BULLET.get());
                        output.accept(ModItems.AP_BULLET.get());
                        output.accept(ModItems.PRECISION_HEAVY_BULLET.get());
                        output.accept(ModItems.SHOTGUN_PELLET_CLUSTER.get());

                        // Propellant buckets
                        output.accept(ModItems.STANDARD_GUNPOWDER_MIX_BUCKET.get());
                        output.accept(ModItems.REFINED_GUNPOWDER_MIX_BUCKET.get());
                        output.accept(ModItems.BOOSTED_GUNPOWDER_MIX_BUCKET.get());
                    })
                    .build()
    );

    private ModCreativeTabs() {}

    public static void register(IEventBus modEventBus) {
        TABS.register(modEventBus);
    }
}
