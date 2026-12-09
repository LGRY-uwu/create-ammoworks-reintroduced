package com.createammoworks.registry;

import com.createammoworks.CreateAmmoworksMod;
import net.minecraft.core.registries.Registries;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.FlowingFluid;
import net.minecraft.world.level.material.Fluid;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.SoundActions;
import net.neoforged.neoforge.fluids.BaseFlowingFluid;
import net.neoforged.neoforge.fluids.FluidType;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

import java.util.function.Supplier;

public final class ModFluids {
    public static final DeferredRegister<FluidType> FLUID_TYPES =
            DeferredRegister.create(NeoForgeRegistries.Keys.FLUID_TYPES, CreateAmmoworksMod.MOD_ID);
    public static final DeferredRegister<Fluid> FLUIDS =
            DeferredRegister.create(Registries.FLUID, CreateAmmoworksMod.MOD_ID);
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(CreateAmmoworksMod.MOD_ID);

    public static final DeferredHolder<FluidType, FluidType> STANDARD_GUNPOWDER_MIX_TYPE =
            FLUID_TYPES.register("standard_gunpowder_mix", () -> new FluidType(
                    FluidType.Properties.create()
                            .viscosity(1200)
                            .density(1100)
                            .sound(SoundActions.BUCKET_FILL, SoundEvents.SAND_BREAK)
                            .sound(SoundActions.BUCKET_EMPTY, SoundEvents.SAND_PLACE)
                            .descriptionId("fluid_type.create_ammoworks.standard_gunpowder_mix")
            ));

    public static final DeferredHolder<FluidType, FluidType> REFINED_GUNPOWDER_MIX_TYPE =
            FLUID_TYPES.register("refined_gunpowder_mix", () -> new FluidType(
                    FluidType.Properties.create()
                            .viscosity(1300)
                            .density(1150)
                            .sound(SoundActions.BUCKET_FILL, SoundEvents.SAND_BREAK)
                            .sound(SoundActions.BUCKET_EMPTY, SoundEvents.SAND_PLACE)
                            .descriptionId("fluid_type.create_ammoworks.refined_gunpowder_mix")
            ));

    public static final DeferredHolder<FluidType, FluidType> BOOSTED_GUNPOWDER_MIX_TYPE =
            FLUID_TYPES.register("boosted_gunpowder_mix", () -> new FluidType(
                    FluidType.Properties.create()
                            .viscosity(1500)
                            .density(1200)
                            .lightLevel(7)
                            .sound(SoundActions.BUCKET_FILL, SoundEvents.SAND_BREAK)
                            .sound(SoundActions.BUCKET_EMPTY, SoundEvents.SAND_PLACE)
                            .descriptionId("fluid_type.create_ammoworks.boosted_gunpowder_mix")
            ));

    public static final DeferredHolder<Fluid, FlowingFluid> STANDARD_GUNPOWDER_MIX =
            FLUIDS.register("standard_gunpowder_mix", () -> new BaseFlowingFluid.Source(ModFluids.STANDARD_PROPERTIES));
    public static final DeferredHolder<Fluid, FlowingFluid> FLOWING_STANDARD_GUNPOWDER_MIX =
            FLUIDS.register("flowing_standard_gunpowder_mix", () -> new BaseFlowingFluid.Flowing(ModFluids.STANDARD_PROPERTIES));
    public static final DeferredBlock<LiquidBlock> STANDARD_GUNPOWDER_MIX_BLOCK =
            BLOCKS.register("standard_gunpowder_mix", () -> new LiquidBlock(
                    STANDARD_GUNPOWDER_MIX.get(),
                    BlockBehaviour.Properties.ofFullCopy(Blocks.WATER).noLootTable()
            ));

    public static final DeferredHolder<Fluid, FlowingFluid> REFINED_GUNPOWDER_MIX =
            FLUIDS.register("refined_gunpowder_mix", () -> new BaseFlowingFluid.Source(ModFluids.REFINED_PROPERTIES));
    public static final DeferredHolder<Fluid, FlowingFluid> FLOWING_REFINED_GUNPOWDER_MIX =
            FLUIDS.register("flowing_refined_gunpowder_mix", () -> new BaseFlowingFluid.Flowing(ModFluids.REFINED_PROPERTIES));
    public static final DeferredBlock<LiquidBlock> REFINED_GUNPOWDER_MIX_BLOCK =
            BLOCKS.register("refined_gunpowder_mix", () -> new LiquidBlock(
                    REFINED_GUNPOWDER_MIX.get(),
                    BlockBehaviour.Properties.ofFullCopy(Blocks.WATER).noLootTable()
            ));

    public static final DeferredHolder<Fluid, FlowingFluid> BOOSTED_GUNPOWDER_MIX =
            FLUIDS.register("boosted_gunpowder_mix", () -> new BaseFlowingFluid.Source(ModFluids.BOOSTED_PROPERTIES));
    public static final DeferredHolder<Fluid, FlowingFluid> FLOWING_BOOSTED_GUNPOWDER_MIX =
            FLUIDS.register("flowing_boosted_gunpowder_mix", () -> new BaseFlowingFluid.Flowing(ModFluids.BOOSTED_PROPERTIES));
    public static final DeferredBlock<LiquidBlock> BOOSTED_GUNPOWDER_MIX_BLOCK =
            BLOCKS.register("boosted_gunpowder_mix", () -> new LiquidBlock(
                    BOOSTED_GUNPOWDER_MIX.get(),
                    BlockBehaviour.Properties.ofFullCopy(Blocks.WATER).noLootTable()
            ));

    private static final BaseFlowingFluid.Properties STANDARD_PROPERTIES = makeProperties(
            STANDARD_GUNPOWDER_MIX_TYPE,
            STANDARD_GUNPOWDER_MIX,
            FLOWING_STANDARD_GUNPOWDER_MIX,
            ModItems.STANDARD_GUNPOWDER_MIX_BUCKET,
            STANDARD_GUNPOWDER_MIX_BLOCK
    );

    private static final BaseFlowingFluid.Properties REFINED_PROPERTIES = makeProperties(
            REFINED_GUNPOWDER_MIX_TYPE,
            REFINED_GUNPOWDER_MIX,
            FLOWING_REFINED_GUNPOWDER_MIX,
            ModItems.REFINED_GUNPOWDER_MIX_BUCKET,
            REFINED_GUNPOWDER_MIX_BLOCK
    );

    private static final BaseFlowingFluid.Properties BOOSTED_PROPERTIES = makeProperties(
            BOOSTED_GUNPOWDER_MIX_TYPE,
            BOOSTED_GUNPOWDER_MIX,
            FLOWING_BOOSTED_GUNPOWDER_MIX,
            ModItems.BOOSTED_GUNPOWDER_MIX_BUCKET,
            BOOSTED_GUNPOWDER_MIX_BLOCK
    );

    private static BaseFlowingFluid.Properties makeProperties(
            Supplier<FluidType> type,
            Supplier<? extends Fluid> still,
            Supplier<? extends Fluid> flowing,
            DeferredItem<?> bucket,
            DeferredBlock<LiquidBlock> block
    ) {
        return new BaseFlowingFluid.Properties(type, still, flowing)
                .slopeFindDistance(3)
                .levelDecreasePerBlock(2)
                .bucket(bucket)
                .block(block);
    }

    private ModFluids() {}

    public static void register(IEventBus modEventBus) {
        FLUID_TYPES.register(modEventBus);
        FLUIDS.register(modEventBus);
        BLOCKS.register(modEventBus);
    }
}
