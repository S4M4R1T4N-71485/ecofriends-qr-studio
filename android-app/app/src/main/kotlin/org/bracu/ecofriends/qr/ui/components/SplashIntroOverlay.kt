package org.bracu.ecofriends.qr.ui.components

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import org.bracu.ecofriends.qr.R
import org.bracu.ecofriends.qr.ui.theme.EcoNavy
import org.bracu.ecofriends.qr.ui.theme.TextMuted
import org.bracu.ecofriends.qr.ui.theme.TextPrimary

@Composable
fun SplashIntroOverlay(
    visible: Boolean,
    onFinished: () -> Unit,
) {
    val logoScale = remember { Animatable(0.84f) }
    val contentAlpha = remember { Animatable(0f) }

    LaunchedEffect(visible) {
        if (visible) {
            contentAlpha.animateTo(1f, animationSpec = tween(320, easing = FastOutSlowInEasing))
            logoScale.animateTo(1f, animationSpec = tween(420, easing = FastOutSlowInEasing))
            delay(650)
            onFinished()
        }
    }

    AnimatedVisibility(
        visible = visible,
        exit = fadeOut(animationSpec = tween(300)),
    ) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .background(EcoNavy)
                .clickable(
                    interactionSource = remember { MutableInteractionSource() },
                    indication = null,
                    onClick = onFinished,
                ),
            contentAlignment = Alignment.Center,
        ) {
            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center,
                modifier = Modifier.alpha(contentAlpha.value),
            ) {
                Image(
                    painter = painterResource(id = R.drawable.ecofriends_logo),
                    contentDescription = "EcoFriends Logo",
                    modifier = Modifier
                        .size(112.dp)
                        .scale(logoScale.value)
                        .clip(RoundedCornerShape(26.dp)),
                )
                Spacer(modifier = Modifier.height(18.dp))
                Text(
                    text = "EcoFriends",
                    color = TextPrimary,
                    fontSize = 22.sp,
                    fontWeight = FontWeight.SemiBold,
                )
                Spacer(modifier = Modifier.height(4.dp))
                Text(
                    text = "QR Studio",
                    color = TextMuted,
                    fontSize = 13.sp,
                    letterSpacing = 1.2.sp,
                )
            }
        }
    }
}
