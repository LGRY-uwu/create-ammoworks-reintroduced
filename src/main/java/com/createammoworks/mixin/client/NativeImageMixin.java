package com.createammoworks.mixin.client;

import com.mojang.blaze3d.platform.NativeImage;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(NativeImage.class)
public abstract class NativeImageMixin {
    @Shadow
    private long pixels;

    @Shadow
    private static void setFilter(boolean blur, boolean mipmap) {}

    @Inject(method = "_upload(IIIIIIIZZZZ)V", at = @At("HEAD"), cancellable = true)
    private void createAmmoworks$skipUploadIfUnallocated(
            int level,
            int xOffset,
            int yOffset,
            int unpackSkipPixels,
            int unpackSkipRows,
            int width,
            int height,
            boolean blur,
            boolean clamp,
            boolean mipmap,
            boolean autoClose,
            CallbackInfo ci
    ) {
        if (this.pixels == 0L) {
            setFilter(blur, mipmap);
            ci.cancel();
        }
    }
}
