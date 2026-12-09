package com.createammoworks.compat.jei;

import com.createammoworks.CreateAmmoworksMod;
import com.createammoworks.compat.AmmoProductionOverviewData;
import com.createammoworks.registry.ModItems;
import mezz.jei.api.IModPlugin;
import mezz.jei.api.JeiPlugin;
import mezz.jei.api.gui.builder.IRecipeLayoutBuilder;
import mezz.jei.api.gui.drawable.IDrawable;
import mezz.jei.api.gui.ingredient.IRecipeSlotsView;
import mezz.jei.api.helpers.IGuiHelper;
import mezz.jei.api.recipe.IFocusGroup;
import mezz.jei.api.recipe.RecipeIngredientRole;
import mezz.jei.api.recipe.RecipeType;
import mezz.jei.api.recipe.category.IRecipeCategory;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.Ingredient;
import net.neoforged.fml.ModList;

@JeiPlugin
public class AmmoworksJeiPlugin implements IModPlugin {
    public static final ResourceLocation PLUGIN_ID =
            ResourceLocation.fromNamespaceAndPath(CreateAmmoworksMod.MOD_ID, "jei_plugin");

    public static final RecipeType<AmmoProductionOverviewData> AMMO_OVERVIEW_TYPE =
            RecipeType.create(CreateAmmoworksMod.MOD_ID, "ammo_overview", AmmoProductionOverviewData.class);

    @Override
    public ResourceLocation getPluginUid() {
        return PLUGIN_ID;
    }

    @Override
    public void registerCategories(mezz.jei.api.registration.IRecipeCategoryRegistration registration) {
        if (ModList.get().isLoaded("emi")) {
            return;
        }
        registration.addRecipeCategories(new AmmoOverviewJeiCategory(registration.getJeiHelpers().getGuiHelper()));
    }

    @Override
    public void registerRecipes(mezz.jei.api.registration.IRecipeRegistration registration) {
        if (ModList.get().isLoaded("emi")) {
            return;
        }
        registration.addRecipes(AMMO_OVERVIEW_TYPE, AmmoProductionOverviewData.ALL_AMMO);
    }

    @Override
    public void registerRecipeCatalysts(mezz.jei.api.registration.IRecipeCatalystRegistration registration) {
        if (ModList.get().isLoaded("emi")) {
            return;
        }
        for (String machine : new String[]{"mechanical_saw", "mechanical_press", "spout", "deployer", "mechanical_mixer"}) {
            ItemStack stack = AmmoProductionOverviewData.optionalItem("create", machine);
            if (!stack.isEmpty()) {
                registration.addRecipeCatalyst(stack, AMMO_OVERVIEW_TYPE);
            }
        }
    }

    private static final class AmmoOverviewJeiCategory implements IRecipeCategory<AmmoProductionOverviewData> {
        private final IDrawable icon;

        AmmoOverviewJeiCategory(IGuiHelper guiHelper) {
            this.icon = guiHelper.createDrawableItemStack(new ItemStack(ModItems.FMJ_BULLET.get()));
        }

        @Override
        public RecipeType<AmmoProductionOverviewData> getRecipeType() {
            return AMMO_OVERVIEW_TYPE;
        }

        @Override
        public Component getTitle() {
            return Component.translatable("gui.create_ammoworks.ammo_overview.title");
        }

        @Override
        public int getWidth() {
            return 176;
        }

        @Override
        public int getHeight() {
            return 86;
        }

        @Override
        public IDrawable getIcon() {
            return icon;
        }

        @Override
        public void setRecipe(IRecipeLayoutBuilder builder, AmmoProductionOverviewData data, IFocusGroup focuses) {
            // Row 1: Casing
            builder.addSlot(RecipeIngredientRole.INPUT, 45, 17).setStandardSlotBackground()
                    .addIngredients(AmmoProductionOverviewData.TAG_BRASS_PLATES);
            builder.addSlot(RecipeIngredientRole.INPUT, 75, 17).setStandardSlotBackground()
                    .addItemStack(new ItemStack(ModItems.BRASS_BLANK.get()));
            if (data.annealed()) {
                builder.addSlot(RecipeIngredientRole.INPUT, 105, 17).setStandardSlotBackground()
                        .addItemStack(new ItemStack(ModItems.ANNEALED_BRASS_BLANK.get()));
                builder.addSlot(RecipeIngredientRole.INPUT, 135, 17).setStandardSlotBackground()
                        .addItemStack(new ItemStack(data.casing().get()));
            } else {
                builder.addSlot(RecipeIngredientRole.INPUT, 105, 17).setStandardSlotBackground()
                        .addItemStack(new ItemStack(data.casing().get()));
            }

            // Row 2: Bullet
            int bx = 45;
            for (Ingredient sub : data.bulletSubIngredients()) {
                builder.addSlot(RecipeIngredientRole.INPUT, bx, 39).setStandardSlotBackground()
                        .addIngredients(sub);
                bx += 20;
            }
            builder.addSlot(RecipeIngredientRole.INPUT, bx + 12, 39).setStandardSlotBackground()
                    .addItemStack(new ItemStack(data.bullet().get()));

            // Row 3: Propellant
            int px = 45;
            builder.addSlot(RecipeIngredientRole.INPUT, px, 61).setStandardSlotBackground()
                    .addIngredients(AmmoProductionOverviewData.TAG_GUNPOWDERS);
            px += 20;
            if (data.propellantTier() >= 2) {
                builder.addSlot(RecipeIngredientRole.INPUT, px, 61).setStandardSlotBackground()
                        .addIngredients(AmmoProductionOverviewData.TAG_ZINC_NUGGETS);
                px += 20;
            }
            if (data.propellantTier() >= 3) {
                builder.addSlot(RecipeIngredientRole.INPUT, px, 61).setStandardSlotBackground()
                        .addItemStack(new ItemStack(Items.BLAZE_POWDER));
                px += 20;
            }
            builder.addSlot(RecipeIngredientRole.INPUT, px + 12, 61).setStandardSlotBackground()
                    .addFluidStack(data.propellant().get(), data.propellantMb())
                    .setFluidRenderer(Math.max(data.propellantMb(), 30), false, 16, 16);

            ItemStack ammoStack = data.createAmmoStack();
            if (!ammoStack.isEmpty()) {
                builder.addSlot(RecipeIngredientRole.OUTPUT, 148, 56).setOutputSlotBackground()
                        .addItemStack(ammoStack);
            }
        }

        @Override
        public void draw(AmmoProductionOverviewData data, IRecipeSlotsView recipeSlotsView, GuiGraphics guiGraphics, double mouseX, double mouseY) {
            Font font = Minecraft.getInstance().font;
            ItemStack ammoStack = data.createAmmoStack();
            Component title = ammoStack.isEmpty()
                    ? Component.literal("tacz:" + data.ammoId())
                    : ammoStack.getHoverName();

            guiGraphics.drawString(font, title, 4, 2, 0x3F3F3F, false);
            guiGraphics.drawString(font, Component.translatable("gui.create_ammoworks.ammo_overview.casing"), 4, 21, 0x555555, false);
            guiGraphics.drawString(font, Component.translatable("gui.create_ammoworks.ammo_overview.bullet"), 4, 43, 0x555555, false);
            guiGraphics.drawString(font, Component.translatable("gui.create_ammoworks.ammo_overview.propellant"), 4, 65, 0x555555, false);
        }
    }
}
