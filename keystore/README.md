# Chave de debug

`debug.keystore` assina os APKs de debug gerados no GitHub Actions. Ela fica no
repositório de propósito: assim todo build sai com a mesma assinatura e uma versão
nova instala por cima da anterior (`adb install -r`).

É uma chave só para testes (senha `android`). **Não use para publicar na Play Store:**
crie uma chave própria e guarde fora do repositório.

`app-debug.keystore` (senha `android`, alias `appdebug`) assina o app GWF Faces nos
builds de teste. O Watch Face Push exige que o app e as faces tenham chaves
diferentes. Para a Play Store o app usa a sua chave de upload, que fica só nos
segredos do GitHub (veja `docs/publicar-na-play-store.md`).
