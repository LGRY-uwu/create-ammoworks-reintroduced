package com.createammoworks;

import com.createammoworks.client.ModClientSetup;
import com.createammoworks.registry.ModCreativeTabs;
import com.createammoworks.registry.ModFluids;
import com.createammoworks.registry.ModItems;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.loading.FMLEnvironment;

@Mod(CreateAmmoworksMod.MOD_ID)
public class CreateAmmoworksMod {
    public static final String MOD_ID = "create_ammoworks";

    public CreateAmmoworksMod(IEventBus modEventBus) {
        ModFluids.register(modEventBus);
        ModItems.register(modEventBus);
        ModCreativeTabs.register(modEventBus);

        if (FMLEnvironment.dist == Dist.CLIENT) {
            modEventBus.addListener(ModClientSetup::registerClientExtensions);
        }
    }
}
