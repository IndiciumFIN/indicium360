import ast,sys
t=ast.parse(open(sys.argv[1]).read());t.body=[x for x in t.body if isinstance(x,ast.ClassDef)];exec(compile(t,'test','exec'));s=AnaliseFinanceiraService
for i in [1,-1]:
 for j in [1,-1]:
  d={k:{'grupos':[{'nome':k+' Não Circulante','saldo':a},{'nome':k+' Circulante','saldo':b}][::o]} for k,a,b,o in [('ativo',900,200,i),('passivo',300,100,j)]}
  a=s._obter_ativo_circulante(d);p=s._obter_passivo_circulante(d);print(a,p,s._calcular_indicadores_liquidez(a,p,1100)['liquidez_corrente']['valor'])
for p in [100,0]:print(s._calcular_indicadores_liquidez(200,p,1100))
