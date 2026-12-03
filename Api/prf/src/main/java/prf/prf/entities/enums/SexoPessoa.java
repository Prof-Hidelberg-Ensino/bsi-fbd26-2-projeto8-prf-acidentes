package prf.prf.entities.enums;


public enum SexoPessoa {
    MASCULINO("Masculino"),
    FEMININO("Feminino"),
    INVALIDO("Inválido"),
    NAO_INFORMADO("Não Informado");

    private String sexo;

    public String getSexo() {
        return sexo;
    }

    SexoPessoa(String sexo) {
        this.sexo = sexo;
    }
}
