# Chave de debug

`debug.keystore` assina os APKs de debug gerados no GitHub Actions. Ela fica no
repositório de propósito: assim todo build sai com a mesma assinatura e uma versão
nova instala por cima da anterior (`adb install -r`).

É uma chave só para testes (senha `android`). **Não use para publicar na Play Store:**
crie uma chave própria e guarde fora do repositório.
