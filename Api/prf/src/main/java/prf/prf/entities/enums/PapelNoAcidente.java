package prf.prf.entities.enums;

public enum PapelNoAcidente {
    CONDUTOR("Condutor"),
    PASSAGEIRO("Passageiro"),
    PEDESTRE("Pedestre");

    private String papel;

    public String getPapel() {
        return papel;
    }

    PapelNoAcidente(String papel) {
        this.papel = papel;
    }
}
