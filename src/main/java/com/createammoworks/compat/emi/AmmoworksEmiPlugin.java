package com.createammoworks.compat.emi;

import com.createammoworks.CreateAmmoworksMod;
import com.createammoworks.compat.AmmoProductionOverviewData;
import com.createammoworks.registry.ModItems;
import dev.emi.emi.api.EmiEntrypoint;
import dev.emi.emi.api.EmiPlugin;
import dev.emi.emi.api.EmiRegistry;
import dev.emi.emi.api.recipe.BasicEmiRecipe;
import dev.emi.emi.api.recipe.EmiRecipeCategory;
import dev.emi.emi.api.stack.EmiIngredient;
import dev.emi.emi.api.stack.EmiStack;
import dev.emi.emi.api.widget.WidgetHolder;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.Ingredient;

@EmiEntrypoint
public class AmmoworksEmiPlugin implements EmiPlugin {
    public static final ResourceLocation CATEGORY_ID =
            ResourceLocation.fromNamespaceAndPath(CreateAmmoworksMod.MOD_ID, "ammo_overview");

    public static final EmiRecipeCategory AMMO_OVERVIEW_CATEGORY =
            new EmiRecipeCategory(CATEGORY_ID, EmiStack.of(ModItems.FMJ_BULLET.get()));

    @Override
    public void register(EmiRegistry registry) {
        registry.addCategory(AMMO_OVERVIEW_CATEGORY);

        for (String machine : new String[]{"mechanical_saw", "mechanical_press", "spout", "deployer", "mechanical_mixer"}) {
            ItemStack stack = AmmoProductionOverviewData.optionalItem("create", machine);
            if (!stack.isEmpty()) {
                registry.addWorkstation(AMMO_OVERVIEW_CATEGORY, EmiStack.of(stack));
            }
        }

        for (AmmoProductionOverviewData data : AmmoProductionOverviewData.ALL_AMMO) {
            registry.addRecipe(new AmmoOverviewEmiRecipe(data));
        }
    }

    private static final class AmmoOverviewEmiRecipe extends BasicEmiRecipe {
        private final AmmoProductionOverviewData data;
        private final ItemStack ammoStack;

        AmmoOverviewEmiRecipe(AmmoProductionOverviewData data) {
            super(
                    AMMO_OVERVIEW_CATEGORY,
                    ResourceLocation.fromNamespaceAndPath(CreateAmmoworksMod.MOD_ID, "/ammo_overview/" + data.ammoId()),
                    176,
                    86
            );
            this.data = data;
            this.ammoStack = data.createAmmoStack();

            this.inputs.add(EmiStack.of(data.casing().get()));
            this.inputs.add(EmiStack.of(data.bullet().get()));
            this.inputs.add(EmiStack.of(data.propellant().get(), data.propellantMb()));
            this.inputs.add(EmiIngredient.of(AmmoProductionOverviewData.TAG_BRASS_PLATES));
            this.inputs.add(EmiStack.of(ModItems.BRASS_BLANK.get()));
            if (data.annealed()) {
                this.inputs.add(EmiStack.of(ModItems.ANNEALED_BRASS_BLANK.get()));
            }
            for (Ingredient ing : data.bulletSubIngredients()) {
                this.inputs.add(EmiIngredient.of(ing));
            }
            this.inputs.add(EmiIngredient.of(AmmoProductionOverviewData.TAG_GUNPOWDERS));
            if (data.propellantTier() >= 2) {
                this.inputs.add(EmiIngredient.of(AmmoProductionOverviewData.TAG_ZINC_NUGGETS));
            }
            if (data.propellantTier() >= 3) {
                this.inputs.add(EmiStack.of(Items.BLAZE_POWDER));
            }

            if (!ammoStack.isEmpty()) {
                this.outputs.add(EmiStack.of(ammoStack));
            }
        }

        @Override
        public void addWidgets(WidgetHolder widgets) {
            // Header
            Component title = ammoStack.isEmpty()
                    ? Component.literal("tacz:" + data.ammoId())
                    : ammoStack.getHoverName();
            widgets.addText(title, 4, 2, 0x3F3F3F, false);

            // Row 1: Casing (y=16)
            widgets.addText(Component.translatable("gui.create_ammoworks.ammo_overview.casing"), 4, 21, 0x555555, false);
            widgets.addSlot(EmiIngredient.of(AmmoProductionOverviewData.TAG_BRASS_PLATES), 44, 16);
            widgets.addText(Component.literal("→"), 64, 21, 0x666666, false);
            widgets.addSlot(EmiStack.of(ModItems.BRASS_BLANK.get()), 74, 16);
            if (data.annealed()) {
                widgets.addText(Component.literal("→"), 94, 21, 0x666666, false);
                widgets.addSlot(EmiStack.of(ModItems.ANNEALED_BRASS_BLANK.get()), 104, 16)
                        .appendTooltip(Component.translatable("gui.create_ammoworks.ammo_overview.blasting"));
                widgets.addText(Component.literal("→"), 124, 21, 0x666666, false);
                widgets.addSlot(EmiStack.of(data.casing().get()), 134, 16)
                        .appendTooltip(Component.translatable("gui.create_ammoworks.ammo_overview.yield", data.casingYield()));
            } else {
                widgets.addText(Component.literal("→"), 94, 21, 0x666666, false);
                widgets.addSlot(EmiStack.of(data.casing().get()), 104, 16)
                        .appendTooltip(Component.translatable("gui.create_ammoworks.ammo_overview.yield", data.casingYield()));
            }

            // Row 2: Bullet (y=38)
            widgets.addText(Component.translatable("gui.create_ammoworks.ammo_overview.bullet"), 4, 43, 0x555555, false);
            int bx = 44;
            for (Ingredient sub : data.bulletSubIngredients()) {
                widgets.addSlot(EmiIngredient.of(sub), bx, 38);
                bx += 20;
            }
            widgets.addText(Component.literal("→"), bx + 2, 43, 0x666666, false);
            widgets.addSlot(EmiStack.of(data.bullet().get()), bx + 12, 38);

            // Row 3: Propellant (y=60)
            widgets.addText(Component.translatable("gui.create_ammoworks.ammo_overview.propellant"), 4, 65, 0x555555, false);
            int px = 44;
            widgets.addSlot(EmiIngredient.of(AmmoProductionOverviewData.TAG_GUNPOWDERS), px, 60);
            px += 20;
            if (data.propellantTier() >= 2) {
                widgets.addSlot(EmiIngredient.of(AmmoProductionOverviewData.TAG_ZINC_NUGGETS), px, 60);
                px += 20;
            }
            if (data.propellantTier() >= 3) {
                widgets.addSlot(EmiStack.of(Items.BLAZE_POWDER), px, 60);
                px += 20;
            }
            widgets.addText(Component.literal("→"), px + 2, 65, 0x666666, false);
            widgets.addTank(
                    EmiStack.of(data.propellant().get(), data.propellantMb()),
                    px + 12,
                    60,
                    18,
                    18,
                    Math.max(data.propellantMb(), 30)
            );
            widgets.addText(
                    Component.translatable("gui.create_ammoworks.ammo_overview.propellant_mb", data.propellantMb()),
                    px + 34,
                    65,
                    0x555555,
                    false
            );

            if (!ammoStack.isEmpty()) {
                widgets.addSlot(EmiStack.of(ammoStack), 146, 54)
                        .large(true)
                        .recipeContext(this);
            }
        }
    }
}
