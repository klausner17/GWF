package io.github.gwf.faces

import android.graphics.Color as CorAndroid
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.getValue
import androidx.lifecycle.compose.LifecycleResumeEffect
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.dark(CorAndroid.TRANSPARENT),
            navigationBarStyle = SystemBarStyle.dark(CorAndroid.TRANSPARENT)
        )
        super.onCreate(savedInstanceState)
        setContent {
            val viewModel: GaleriaViewModel = viewModel()
            val estado by viewModel.estado.collectAsStateWithLifecycle()

            // Ao abrir ou voltar para o app, confere o relógio de novo.
            LifecycleResumeEffect(Unit) {
                viewModel.procurar()
                onPauseOrDispose { }
            }

            TemaGwf {
                TelaGaleria(
                    estado = estado,
                    catalogo = viewModel.catalogo,
                    aoUsar = viewModel::usar,
                    aoProcurar = viewModel::procurar
                )
            }
        }
    }
}
