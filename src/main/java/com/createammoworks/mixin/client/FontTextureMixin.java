package com.createammoworks.mixin.client;

import com.mojang.blaze3d.platform.GlStateManager;
import net.minecraft.client.gui.font.FontTexture;
import net.minecraft.client.gui.font.GlyphRenderTypes;
import org.lwjgl.system.MemoryUtil;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(FontTexture.class)
public abstract class FontTextureMixin {
    @Inject(method = "<init>", at = @At("RETURN"))
    private void createAmmoworks$clearAndSetFilter(GlyphRenderTypes renderTypes, boolean colored, CallbackInfo ci) {
        // Ensure FontTexture never retains uninitialized VRAM or incomplete mipmap filter state after F3+T
        GlStateManager._texParameter(3553, 10241, 9728); // GL_TEXTURE_MIN_FILTER = GL_NEAREST
        GlStateManager._texParameter(3553, 10240, 9728); // GL_TEXTURE_MAG_FILTER = GL_NEAREST
        int size = 256 * 256 * (colored ? 4 : 1);
        long ptr = MemoryUtil.nmemCalloc(1L, size);
        if (ptr != 0L) {
            try {
                GlStateManager._pixelStore(3314, 0);
                GlStateManager._pixelStore(3316, 0);
                GlStateManager._pixelStore(3315, 0);
                GlStateManager._pixelStore(3317, 1);
                GlStateManager._texSubImage2D(3553, 0, 0, 0, 256, 256, colored ? 6408 : 6403, 5121, ptr);
            } finally {
                MemoryUtil.nmemFree(ptr);
            }
        }
    }
}
