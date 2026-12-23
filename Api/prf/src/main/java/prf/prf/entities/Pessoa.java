package prf.prf.entities;

import jakarta.persistence.*;
import lombok.Data;
import prf.prf.entities.enums.PapelNoAcidente;
import prf.prf.entities.enums.SexoPessoa;


/**
 * @version 0.1
 *
 * @author kauan-teles
 * STATUS: CONCLUÍDO
 */

@Entity
@Table(name = "pessoa")
@Data
public class Pessoa {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id_envolvido")
    private Long idEnvolvido;

    //A decidir o que fazer com essa coluna (generated ou não?)
    @Column(name = "id_pessoa", unique = true)
    private Long idPessoa;

    @Column(name = "estado_fisico", length = 30)
    private String estadoFisico;

    @Column(name = "idade")
    private Integer idade;

    @Column(name = "sexo")
    private SexoPessoa sexo;

    @Column(name = "papel_no_acidente")
    private PapelNoAcidente papelNoAcidente;

    @ManyToOne(optional = true, fetch = FetchType.LAZY)
    @JoinColumn(name = "id_veiculo")
    private Veiculo veiculo;

    @ManyToOne(optional = true, fetch = FetchType.LAZY)
    @JoinColumn(name = "id_acidente")
    private Acidente acidente;
}
