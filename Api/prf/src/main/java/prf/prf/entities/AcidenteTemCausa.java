package prf.prf.entities;

import jakarta.persistence.*;
import lombok.Data;


/**
 * @version 0.1
 *
 * @author kauan-teles
 * STATUS: CONCLUÍDO
 */
@Entity
@Table(name = "acidente_tem_causa")
@Data
public class AcidenteTemCausa {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id_tem_causa")
    Long id;

    @ManyToOne
    @JoinColumn(name = "id_causa")
    private Causa causa;

    @ManyToOne
    @JoinColumn(name = "id_acidente")
    private Acidente acidente;

    @Column(name = "causa_principal")
    boolean causaPrincipal;
}
