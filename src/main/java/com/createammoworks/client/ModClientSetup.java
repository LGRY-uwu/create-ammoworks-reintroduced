package com.createammoworks.client;

import com.createammoworks.CreateAmmoworksMod;
import com.createammoworks.registry.ModFluids;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.neoforge.client.extensions.common.IClientFluidTypeExtensions;
import net.neoforged.neoforge.client.extensions.common.RegisterClientExtensionsEvent;

public final class ModClientSetup {
    private ModClientSetup() {}

    public static void registerClientExtensions(RegisterClientExtensionsEvent event) {
        event.registerFluidType(
                fluidExtensions("standard_gunpowder_mix"),
                ModFluids.STANDARD_GUNPOWDER_MIX_TYPE.get()
        );
        event.registerFluidType(
                fluidExtensions("refined_gunpowder_mix"),
                ModFluids.REFINED_GUNPOWDER_MIX_TYPE.get()
        );
        event.registerFluidType(
                fluidExtensions("boosted_gunpowder_mix"),
                ModFluids.BOOSTED_GUNPOWDER_MIX_TYPE.get()
        );
    }

    private static IClientFluidTypeExtensions fluidExtensions(String name) {
        ResourceLocation still = ResourceLocation.fromNamespaceAndPath(
                CreateAmmoworksMod.MOD_ID, "block/fluid/" + name + "_still"
        );
        ResourceLocation flow = ResourceLocation.fromNamespaceAndPath(
                CreateAmmoworksMod.MOD_ID, "block/fluid/" + name + "_flow"
        );
        return new IClientFluidTypeExtensions() {
            @Override
            public ResourceLocation getStillTexture() {
                return still;
            }

            @Override
            public ResourceLocation getFlowingTexture() {
                return flow;
            }
        };
    }
}
